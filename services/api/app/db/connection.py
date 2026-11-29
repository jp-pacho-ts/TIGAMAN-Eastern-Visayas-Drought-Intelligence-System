import os
from pathlib import Path
from typing import Literal

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

DatabaseStatus = Literal["ok", "unavailable"]


def use_system_libpq(libpq_dir: Path | None) -> None:
    # Windows Application Control blocks the unsigned psycopg_binary DLL, so use
    # pure-Python psycopg with the signed libpq shipped by PostgreSQL itself.
    os.environ.setdefault("PSYCOPG_IMPL", "python")
    if libpq_dir and libpq_dir.is_dir() and str(libpq_dir) not in os.environ["PATH"]:
        os.environ["PATH"] = f"{libpq_dir}{os.pathsep}{os.environ['PATH']}"


def build_engine(database_url: str | None, libpq_dir: Path | None = None) -> Engine | None:
    if not database_url:
        return None
    use_system_libpq(libpq_dir)
    return create_engine(database_url, connect_args={"connect_timeout": 3})


def database_status(engine: Engine | None) -> DatabaseStatus:
    if engine is None:
        return "unavailable"
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return "unavailable"
    return "ok"
