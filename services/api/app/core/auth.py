from collections import deque
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from typing import Annotated
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.core.errors import APIError
from app.db.models import User

SESSION_COOKIE = "tigaman_session"
SESSION_ALGORITHM = "HS256"
SESSION_TOKEN = APIKeyCookie(name=SESSION_COOKIE, auto_error=False)
PASSWORD_HASHER = PasswordHasher()
DUMMY_PASSWORD_HASH = PASSWORD_HASHER.hash(token_urlsafe())
FAILURE_WINDOW = 15 * 60
FAILURE_LIMIT = 5


class LoginRateLimiter:
    def __init__(self) -> None:
        # shortcut: single-process only. Shards bound lock count and let distinct
        # keys verify concurrently while serializing check and record for each key.
        self.shards = [(Lock(), {}) for _ in range(32)]

    @contextmanager
    def attempt(self, email: str, ip: str):
        key = (email, ip)
        lock, failures = self.shards[hash(key) % len(self.shards)]
        with lock:
            cutoff = monotonic() - FAILURE_WINDOW
            for old_key, timestamps in list(failures.items()):
                while timestamps and timestamps[0] <= cutoff:
                    timestamps.popleft()
                if not timestamps:
                    del failures[old_key]
            if len(failures.get(key, ())) >= FAILURE_LIMIT:
                raise APIError(429, "RATE_LIMITED", "Too many failed login attempts")
            try:
                yield
            except InvalidCredentials:
                failures.setdefault(key, deque()).append(monotonic())
                raise


class InvalidCredentials(APIError):
    def __init__(self) -> None:
        super().__init__(401, "INVALID_CREDENTIALS", "Invalid email or password")


def signing_secret(request: Request) -> str:
    settings = request.app.state.settings
    secret = settings.jwt_secret.get_secret_value() if settings.jwt_secret else ""
    if len(secret) < 32 or settings.jwt_ttl_minutes <= 0:
        raise APIError(500, "AUTH_MISCONFIGURED", "Authentication is not configured")
    return secret


def auth_session(request: Request) -> Session:
    engine = request.app.state.engine
    if engine is None:
        raise HTTPException(503, "Database unavailable")
    return Session(engine, join_transaction_mode="create_savepoint")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return PASSWORD_HASHER.verify(password_hash, password)
    except (InvalidHashError, VerificationError):
        return False


def create_session_token(user: User, secret: str, ttl_minutes: int) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(user.id),
            "role": user.role,
            "iat": now,
            "exp": now + timedelta(minutes=ttl_minutes),
        },
        secret,
        algorithm=SESSION_ALGORITHM,
    )


def session_user(
    request: Request,
    secret: Annotated[str, Depends(signing_secret)],
    token: Annotated[str | None, Depends(SESSION_TOKEN)],
) -> User | None:
    if not token:
        return None
    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=[SESSION_ALGORITHM],
            options={"require": ["sub", "role", "iat", "exp"]},
        )
        user_id = UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError):
        return None

    with auth_session(request) as session:
        user = session.get(User, user_id)
        return user if user and user.is_active else None


def current_user(user: Annotated[User | None, Depends(session_user)]) -> User:
    if user is None:
        raise HTTPException(401, "Authentication required")
    return user


def require_admin(user: Annotated[User, Depends(current_user)]) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required")
    return user
