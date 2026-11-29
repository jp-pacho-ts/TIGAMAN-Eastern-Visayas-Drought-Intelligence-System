from typing import Literal

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

DatabaseStatus = Literal["ok", "unavailable"]


def build_engine(database_url: str | None) -> Engine | None:
    if not database_url:
        return None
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
