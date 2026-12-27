"""
Tests for the auth API endpoints (register, login, me).
"""

import os

import pytest
from httpx import AsyncClient

from app.config import get_settings


@pytest.fixture(autouse=True)
def _enable_auth():
    """Turn AUTH on just for this module, then restore so later modules
    (which assume open endpoints) are not broken by the leaked env var."""
    prev_enabled = os.environ.get("AUTH_ENABLED")
    prev_secret = os.environ.get("SECRET_KEY")
    os.environ["AUTH_ENABLED"] = "true"
    os.environ["SECRET_KEY"] = "test-secret-" + "a" * 50
    get_settings.cache_clear()
    yield
    if prev_enabled is None:
        os.environ.pop("AUTH_ENABLED", None)
    else:
        os.environ["AUTH_ENABLED"] = prev_enabled
    if prev_secret is None:
        os.environ.pop("SECRET_KEY", None)
    else:
        os.environ["SECRET_KEY"] = prev_secret
    get_settings.cache_clear()


class TestAuthRegister:
    async def test_register_success(self, client: AsyncClient):
        response = await client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",
                "password": "secret123",
                "full_name": "Test User",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["full_name"] == "Test User"
        assert "hashed_password" not in data

    async def test_register_duplicate_email(self, client: AsyncClient):
        await client.post(
            "/api/auth/register",
            json={
                "email": "dup@example.com",
                "password": "secret123",
            },
        )
        response = await client.post(
            "/api/auth/register",
            json={
                "email": "dup@example.com",
                "password": "secret456",
            },
        )
        assert response.status_code == 409

    async def test_register_short_password(self, client: AsyncClient):
        response = await client.post(
            "/api/auth/register",
            json={
                "email": "short@example.com",
                "password": "123",
            },
        )
        assert response.status_code == 422


class TestAuthLogin:
    async def test_login_success(self, client: AsyncClient):
        # Register first
        await client.post(
            "/api/auth/register",
            json={
                "email": "login@example.com",
                "password": "secret123",
            },
        )
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "login@example.com",
                "password": "secret123",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_wrong_password(self, client: AsyncClient):
        await client.post(
            "/api/auth/register",
            json={
                "email": "wrong@example.com",
                "password": "secret123",
            },
        )
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "wrong@example.com",
                "password": "wrongpassword",
            },
        )
        assert response.status_code == 401

    async def test_login_nonexistent_user(self, client: AsyncClient):
        response = await client.post(
            "/api/auth/login",
            json={
                "email": "noone@example.com",
                "password": "secret123",
            },
        )
        assert response.status_code == 401


class TestAuthMe:
    async def test_get_me_with_token(self, client: AsyncClient):
        # Register and login
        await client.post(
            "/api/auth/register",
            json={
                "email": "me@example.com",
                "password": "secret123",
                "full_name": "Me User",
            },
        )
        login_res = await client.post(
            "/api/auth/login",
            json={
                "email": "me@example.com",
                "password": "secret123",
            },
        )
        token = login_res.json()["access_token"]

        response = await client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "me@example.com"
        assert data["full_name"] == "Me User"

    async def test_get_me_without_token(self, client: AsyncClient):
        response = await client.get("/api/auth/me")
        assert response.status_code == 401

    async def test_get_me_invalid_token(self, client: AsyncClient):
        response = await client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer invalidtoken"},
        )
        assert response.status_code == 401
