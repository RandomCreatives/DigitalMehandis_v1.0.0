"""Integration tests for auth endpoints."""

import pytest
from httpx import AsyncClient

from app.core.config import Settings
from app.core.security import hash_password, verify_password


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "email": "  Test@Example.com ",
        "password": "Test@1234",
        "full_name": "  Test User  ",
        "organization": "   ",
        "role": "STUDENT",
    })
    assert reg.status_code == 201
    assert reg.json()["email"] == "test@example.com"
    assert reg.json()["full_name"] == "Test User"
    assert reg.json()["organization"] is None

    login = await client.post("/api/v1/auth/login", json={
        "email": "TEST@example.com",
        "password": "Test@1234",
    })
    assert login.status_code == 200
    access_token = login.json()["access_token"]
    assert access_token

    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "test@example.com"

    anonymous_me = await client.get("/api/v1/auth/me")
    assert anonymous_me.status_code == 401


@pytest.mark.asyncio
async def test_register_accepts_simple_password(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "email": "simple@example.com",
        "password": "password1",
    })
    assert reg.status_code == 201


@pytest.mark.asyncio
async def test_register_rejects_admin_role(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "email": "wannabe-admin@example.com",
        "password": "Password1",
        "role": "ADMIN",
    })
    assert reg.status_code == 422


@pytest.mark.asyncio
async def test_duplicate_email(client: AsyncClient):
    payload = {"email": "dup@example.com", "password": "Password1"}
    first = await client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_invalid_login(client: AsyncClient):
    r = await client.post("/api/v1/auth/login", json={"email": "no@one.com", "password": "wrong"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid email or password"


def test_long_password_is_not_truncated():
    long_password = "a1" + "x" * 100
    different_after_72 = "a1" + "x" * 98 + "y"
    password_hash = hash_password(long_password)
    assert verify_password(long_password, password_hash)
    assert not verify_password(different_after_72, password_hash)


def test_cors_origins_are_normalised_and_include_production():
    settings = Settings(
        _env_file=None,
        DATABASE_URL="sqlite+aiosqlite:///./test.db",
        SECRET_KEY="test-secret",
        FRONTEND_URL="https://digitalmehandis.vercel.app/, http://localhost:3000/",
    )
    origins = settings.allowed_cors_origins()
    assert "https://digitalmehandis.vercel.app" in origins
    assert "http://localhost:3000" in origins
    assert "http://127.0.0.1:3000" in origins
    assert all(not origin.endswith("/") for origin in origins)
    assert len(origins) == len(set(origins))

    import re

    pattern = re.compile(settings.cors_origin_regex())
    assert pattern.match("https://digitalmehandis.vercel.app")
    assert pattern.match("https://digitalmehandis-emerkato.vercel.app")
    assert pattern.match("https://digitalmehandis-git-main-emerkato.vercel.app")
    assert pattern.match("https://digitalmehandis-j4tb6uyxo-emerkato.vercel.app")
    assert not pattern.match("https://digitalmehandisevil.vercel.app")
    assert not pattern.match("https://digitalmehandis.evil.com")
    assert not pattern.match("https://someone-else.vercel.app")
