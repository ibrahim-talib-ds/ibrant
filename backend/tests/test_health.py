"""ZORVI — health endpoint tests (real DB round-trip, session loop)."""
import pytest


@pytest.mark.asyncio(loop_scope="session")
async def test_health_ok(client):
    r = await client.get("/health")
    assert r.status_code == 200, r.text
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    data = r.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert data["service"] == "ibrant"
    assert "PostgreSQL" in data["db_version"]


@pytest.mark.asyncio(loop_scope="session")
async def test_health_versioned(client):
    r = await client.get("/api/v1/health")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"


@pytest.mark.asyncio(loop_scope="session")
async def test_cors_allows_ibrant_frontend(client):
    response = await client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://ibrant.vercel.app",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200, response.text
    assert response.headers.get("access-control-allow-origin") == "https://ibrant.vercel.app"


@pytest.mark.asyncio(loop_scope="session")
async def test_cors_rejects_untrusted_frontend(client):
    response = await client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.asyncio(loop_scope="session")
async def test_cors_allows_local_next_dev_port(client):
    response = await client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:3001",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200, response.text
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3001"
