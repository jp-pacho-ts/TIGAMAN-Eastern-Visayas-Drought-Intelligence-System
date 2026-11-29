from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import select

from app.core.auth import (
    DUMMY_PASSWORD_HASH,
    SESSION_COOKIE,
    InvalidCredentials,
    auth_session,
    create_session_token,
    current_user,
    session_user,
    signing_secret,
    verify_password,
)
from app.core.responses import ResponseMeta, SuccessResponse
from app.db.models import ActivityLog, User

router = APIRouter(prefix="/auth", tags=["auth"])


class Credentials(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    password: SecretStr = Field(min_length=1, max_length=1024)


class PublicUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    display_name: str
    role: Literal["viewer", "admin"]


class AuthData(BaseModel):
    user: PublicUser


def auth_meta() -> ResponseMeta:
    return ResponseMeta(is_synthetic=False, data_sources=[])


def secure_cookie(request: Request) -> bool:
    return request.url.scheme == "https" or request.url.hostname not in {
        "localhost",
        "127.0.0.1",
        "::1",
    }


@router.post("/login")
def login(
    credentials: Credentials,
    request: Request,
    response: Response,
    secret: Annotated[str, Depends(signing_secret)],
) -> SuccessResponse[AuthData]:
    email = credentials.email.strip()
    ip = request.client.host if request.client else ""
    with (
        request.app.state.login_rate_limiter.attempt(email.lower(), ip),
        auth_session(request) as session,
    ):
        user = session.scalar(select(User).where(User.email == email))
        matches = verify_password(
            credentials.password.get_secret_value(),
            user.password_hash if user else DUMMY_PASSWORD_HASH,
        )
        accepted = user is not None and user.is_active and matches
        session.add(
            ActivityLog(
                user_id=user.id if user else None,
                action="login_success" if accepted else "login_failure",
                metadata_json={} if accepted else {"email": email},
            )
        )
        if not accepted:
            session.commit()
            raise InvalidCredentials()

        ttl = request.app.state.settings.jwt_ttl_minutes
        token = create_session_token(user, secret, ttl)
        data = AuthData(user=PublicUser.model_validate(user))
        session.commit()

    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        samesite="lax",
        path="/",
        secure=secure_cookie(request),
        max_age=ttl * 60,
    )
    return SuccessResponse(data=data, meta=auth_meta())


@router.get("/me")
def me(
    response: Response, user: Annotated[User, Depends(current_user)]
) -> SuccessResponse[AuthData]:
    response.headers["Cache-Control"] = "no-store"
    return SuccessResponse(
        data=AuthData(user=PublicUser.model_validate(user)), meta=auth_meta()
    )


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    user: Annotated[User | None, Depends(session_user)],
) -> SuccessResponse[dict[str, bool]]:
    if user:
        with auth_session(request) as session:
            session.add(ActivityLog(user_id=user.id, action="logout"))
            session.commit()
    response.headers["Cache-Control"] = "no-store"
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        httponly=True,
        samesite="lax",
        secure=secure_cookie(request),
    )
    return SuccessResponse(data={"logged_out": True}, meta=auth_meta())
