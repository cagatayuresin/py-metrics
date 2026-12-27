import os

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()

# Ensure DB directory exists
os.makedirs(
    os.path.dirname(settings.database_url.replace("sqlite+aiosqlite:///", "")), exist_ok=True
)

engine = create_async_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False, "timeout": 30},
)


@event.listens_for(engine.sync_engine, "connect")
def _configure_sqlite_connection(dbapi_connection, _connection_record):
    """Keep SQLite responsive while workers write and the UI reads."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA busy_timeout=30000")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncSession:
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


_ANALYSIS_COLUMNS = {
    "declared_dependencies": "INTEGER",
    "dependency_manifest": "VARCHAR(200)",
    "dependency_audit_status": "VARCHAR(40)",
    "dependency_vuln_count": "INTEGER",
    "total_ruff_issues": "INTEGER",
    "total_bandit_high": "INTEGER",
    "maintainability_score": "FLOAT",
}
_FILE_METRIC_COLUMNS = {
    "fan_in": "INTEGER",
    "ruff_issues": "INTEGER",
    "ruff_errors": "INTEGER",
    "ruff_warnings": "INTEGER",
    "bandit_issues": "INTEGER",
    "bandit_high": "INTEGER",
    "bandit_medium": "INTEGER",
    "bandit_low": "INTEGER",
}


def _ensure_sqlite_columns(sync_conn) -> None:
    """Add newly introduced columns to existing SQLite databases."""
    if sync_conn.dialect.name != "sqlite":
        return
    for table, columns in (("analyses", _ANALYSIS_COLUMNS), ("file_metrics", _FILE_METRIC_COLUMNS)):
        existing = {
            row[1] for row in sync_conn.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()
        }
        for name, coltype in columns.items():
            if name not in existing:
                sync_conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {name} {coltype}")


async def init_db():
    async with engine.begin() as conn:
        from app.models.user_model import User  # noqa: F401

        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_ensure_sqlite_columns)
