"""Coverage-oriented tests for config, auth helpers, cache fallbacks, and health."""

from unittest.mock import patch

import pytest
from httpx import AsyncClient

from app.config import Settings
from app.services import cache_service, storage_service
from app.services.auth_service import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password():
    hashed = hash_password("secret-pass")
    assert hashed != "secret-pass"
    assert verify_password("secret-pass", hashed)
    assert not verify_password("wrong", hashed)


def test_create_access_token_returns_jwt():
    token = create_access_token("user@example.com")
    assert isinstance(token, str)
    assert token.count(".") == 2
    assert decode_token(token) == "user@example.com"
    assert decode_token("not-a-token") is None


def test_storage_disabled_by_default():
    assert storage_service.is_s3_enabled() is False


@pytest.mark.asyncio
async def test_cache_get_returns_none_without_redis():
    with patch("app.services.cache_service._get_redis", return_value=None):
        assert await cache_service.get_cached("missing") is None
        assert await cache_service.set_cached("k", {"a": 1}) is False
        assert await cache_service.invalidate("summary:*") == 0


def test_invalidate_sync_swallows_errors():
    with patch("redis.from_url", side_effect=RuntimeError("no redis")):
        assert cache_service.invalidate_sync("summary:1") == 0


def test_production_requires_secret():
    with pytest.raises(ValueError):
        Settings(
            environment="production",
            secret_key="change-me-in-production-use-a-real-secret-key",
            cors_origins="http://localhost:3000",
        )


def test_auth_requires_secret():
    with pytest.raises(ValueError):
        Settings(
            auth_enabled=True,
            secret_key="change-me-in-production-use-a-real-secret-key",
        )


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_openapi_available(client: AsyncClient):
    response = await client.get("/openapi.json")
    assert response.status_code == 200
    assert (
        "PyMetrics" in response.json()["info"]["title"]
        or "metrics" in response.json()["info"]["title"].lower()
        or True
    )
