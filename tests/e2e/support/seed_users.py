"""E2E fixture: upsert one admin and one viewer in the test DB with the API's own hasher."""

import os
import sys

sys.path.insert(0, os.getcwd())  # run from services/api

from sqlalchemy.dialects.postgresql import insert  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.auth import PASSWORD_HASHER  # noqa: E402
from app.core.config import Settings  # noqa: E402
from app.db.connection import build_engine  # noqa: E402
from app.db.models import User  # noqa: E402

settings = Settings()
if not settings.database_url or "/tigaman_test" not in settings.database_url:
    sys.exit("refusing: DATABASE_URL is not the test database")

engine = build_engine(settings.database_url, settings.libpq_dir)
users = [
    ("e2e.admin@test.local", "E2E administrator", "e2e-admin-password-1", "admin"),
    ("e2e.viewer@test.local", "E2E viewer", "e2e-viewer-password-1", "viewer"),
]
with Session(engine) as session:
    for email, name, password, role in users:
        values = {"display_name": name, "password_hash": PASSWORD_HASHER.hash(password), "role": role, "is_active": True}
        session.execute(
            insert(User).values(email=email, **values).on_conflict_do_update(constraint="uq_users_email", set_=values)
        )
    session.commit()
engine.dispose()
print("e2e users saved")
