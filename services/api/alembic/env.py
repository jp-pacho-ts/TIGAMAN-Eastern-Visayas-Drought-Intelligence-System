from alembic import context
from app.core.config import Settings
from app.db.connection import build_engine
from app.db.models import Base


def run_migrations() -> None:
    settings = Settings()
    if context.is_offline_mode():
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL is required for Alembic")
        context.configure(
            url=settings.database_url, target_metadata=Base.metadata, literal_binds=True
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    connection = context.config.attributes.get("connection")
    if connection is not None:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
        return

    # build_engine configures the system libpq before SQLAlchemy loads psycopg.
    engine = build_engine(settings.database_url, settings.libpq_dir)
    if engine is None:
        raise RuntimeError("DATABASE_URL is required for Alembic")
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
