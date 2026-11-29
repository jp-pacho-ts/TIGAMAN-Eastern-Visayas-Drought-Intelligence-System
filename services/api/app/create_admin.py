import argparse
from getpass import getpass

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.auth import PASSWORD_HASHER
from app.core.config import Settings
from app.db.connection import build_engine
from app.db.models import User


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create or update a local TIGAMAN admin."
    )
    parser.add_argument("--email", required=True)
    parser.add_argument("--display-name", required=True)
    args = parser.parse_args()
    email = args.email.strip()
    display_name = args.display_name.strip()
    if not email or len(email) > 254 or "@" not in email or not display_name:
        parser.error("A valid email and display name are required")

    password = getpass("Password: ")
    confirmation = getpass("Confirm password: ")
    if len(password) < 10:
        parser.error("Password must have at least 10 characters")
    if password != confirmation:
        parser.error("Passwords do not match")
    if len(password) > 1024:
        parser.error("Password must have at most 1024 characters")

    settings = Settings()
    engine = build_engine(settings.database_url, settings.libpq_dir)
    if engine is None:
        parser.error("DATABASE_URL is required")
    values = {
        "display_name": display_name,
        "password_hash": PASSWORD_HASHER.hash(password),
        "role": "admin",
        "is_active": True,
    }
    statement = (
        insert(User)
        .values(email=email, **values)
        .on_conflict_do_update(
            constraint="uq_users_email",
            set_=values,
        )
    )
    try:
        with Session(engine, join_transaction_mode="create_savepoint") as session:
            session.execute(statement)
            session.commit()
    finally:
        engine.dispose()
    print("Administrator saved.")


if __name__ == "__main__":
    main()
