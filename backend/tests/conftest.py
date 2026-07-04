"""
Backend test suite — conftest with test fixtures.
Uses an in-memory SQLite database for isolated testing.
"""
import os
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

# Override settings before importing app
os.environ["DATABASE_URL"] = "sqlite+aiosqlite://"
os.environ["CELERY_BROKER_URL"] = "memory://"
os.environ["CELERY_RESULT_BACKEND"] = "cache+memory://"
os.environ["REPOS_DIR"] = "/tmp/test_repos"
os.environ["OUTPUTS_DIR"] = "/tmp/test_outputs"
os.environ["DB_DIR"] = "/tmp/test_db"
# Disable S3 in tests — real MinIO would hijack the "file not on disk" path
# by returning a presigned 307 redirect instead of the expected 404.
os.environ["S3_ENDPOINT_URL"] = ""

from app.database import Base, get_db
from app.main import app


# In-memory async engine for tests
test_engine = create_async_engine("sqlite+aiosqlite://", connect_args={"check_same_thread": False})
TestSession = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSession() as session:
        try:
            yield session
        finally:
            await session.close()


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    """Create tables before each test, drop after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    """Async HTTP client for testing FastAPI endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def db_session():
    """Direct database session for test setup/assertions."""
    async with TestSession() as session:
        yield session
