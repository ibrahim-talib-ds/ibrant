"""Authentication, session lifecycle, and role-boundary tests."""
import hashlib
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, text

from app.core.config import get_settings


def _email(tag: str) -> str:
    return f"{tag}-{uuid.uuid4().hex[:10]}@example.com"


@pytest.mark.asyncio(loop_scope="session")
async def test_register_success(client, clean_test_users):
    email = _email("reg")
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass123", "full_name": "Test"},
    )
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["email"] == email.lower()
    assert {role["name"] for role in data["roles"]} == {"student"}
    assert "id" in data
    body = str(data)
    assert "password" not in body
    assert "password_hash" not in body


@pytest.mark.asyncio(loop_scope="session")
async def test_register_duplicate_email(client, clean_test_users):
    email = _email("dup")
    payload = {"email": email, "password": "StrongPass123"}
    r1 = await client.post("/api/v1/auth/register", json=payload)
    assert r1.status_code == 201, r1.text
    r2 = await client.post("/api/v1/auth/register", json=payload)
    assert r2.status_code == 409, r2.text


@pytest.mark.asyncio(loop_scope="session")
async def test_register_weak_password(client, clean_test_users):
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": _email("weak"), "password": "short"},
    )
    assert r.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_login_success(client, clean_test_users):
    email = _email("login")
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass123"},
    )
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    data = r.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] > 0


@pytest.mark.asyncio(loop_scope="session")
async def test_login_wrong_password(client, clean_test_users):
    email = _email("wrong")
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass123"},
    )
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPass999"},
    )
    assert r.status_code == 401


@pytest.mark.asyncio(loop_scope="session")
async def test_login_nonexistent(client, clean_test_users):
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": _email("none"), "password": "StrongPass123"},
    )
    assert r.status_code == 401


@pytest.mark.asyncio(loop_scope="session")
async def test_me_authenticated(client, clean_test_users):
    email = _email("me")
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass123", "full_name": "Me"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    token = login.json()["access_token"]
    r = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["email"] == email.lower()
    assert data["full_name"] == "Me"


@pytest.mark.asyncio(loop_scope="session")
async def test_me_unauthenticated(client):
    r = await client.get("/api/v1/users/me")
    assert r.status_code == 401


@pytest.mark.asyncio(loop_scope="session")
async def test_me_invalid_token(client):
    r = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer not.a.jwt"},
    )
    assert r.status_code == 401


@pytest.mark.asyncio(loop_scope="session")
async def test_refresh_rotation(client, clean_test_users):
    email = _email("refresh")
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    old_refresh = login.json()["refresh_token"]

    r1 = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": old_refresh}
    )
    assert r1.status_code == 200, r1.text
    new_access = r1.json()["access_token"]
    new_refresh = r1.json()["refresh_token"]
    assert new_refresh != old_refresh

    me = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {new_access}"},
    )
    assert me.status_code == 200

    r2 = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": old_refresh}
    )
    assert r2.status_code == 401


@pytest.mark.asyncio(loop_scope="session")
async def test_logout_revokes_refresh(client, clean_test_users):
    email = _email("logout")
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    refresh = login.json()["refresh_token"]

    r1 = await client.post("/api/v1/auth/logout", json={"refresh_token": refresh})
    assert r1.status_code == 200

    r2 = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert r2.status_code == 401


@pytest.mark.asyncio(loop_scope="session")
async def test_login_rejects_invalid_email(client):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "not-an-email", "password": "StrongPass123"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_login_rejects_oversized_password(client):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": _email("oversized"), "password": "x" * 129},
    )
    assert response.status_code == 422


@pytest.mark.asyncio(loop_scope="session")
async def test_change_password_updates_credentials(client, clean_test_users):
    email = _email("change-password")
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    access_token = login.json()["access_token"]
    old_refresh = login.json()["refresh_token"]
    changed = await client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"current_password": "StrongPass123", "new_password": "NewStrongPass456"},
    )
    assert changed.status_code == 200, changed.text
    new_session = changed.json()
    assert new_session["access_token"]
    assert new_session["refresh_token"]

    old_refresh_response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": old_refresh}
    )
    assert old_refresh_response.status_code == 401

    new_refresh_response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": new_session["refresh_token"]}
    )
    assert new_refresh_response.status_code == 200

    old_login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    new_login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "NewStrongPass456"},
    )
    assert old_login.status_code == 401
    assert new_login.status_code == 200



@pytest.mark.asyncio(loop_scope="session")
async def test_oauth_exchange_code_is_single_use(client, clean_test_users):
    registered = await client.post(
        "/api/v1/auth/register",
        json={"email": _email("oauth-code"), "password": "StrongPass123"},
    )
    assert registered.status_code == 201, registered.text

    code = "oauth-" + uuid.uuid4().hex + uuid.uuid4().hex
    code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
    user_id = uuid.UUID(registered.json()["id"])
    engine = create_engine(get_settings().DATABASE_URL_SYNC)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO refresh_tokens (user_id, jti, expires_at) "
                    "VALUES (:user_id, :jti, :expires_at)"
                ),
                {
                    "user_id": user_id,
                    "jti": code_hash,
                    "expires_at": datetime.now(timezone.utc) + timedelta(minutes=2),
                },
            )
    finally:
        engine.dispose()

    first = await client.post("/api/v1/auth/exchange", json={"code": code})
    assert first.status_code == 200, first.text
    assert first.json()["access_token"]
    assert first.json()["refresh_token"]

    replay = await client.post("/api/v1/auth/exchange", json={"code": code})
    assert replay.status_code == 401


@pytest.mark.asyncio(loop_scope="session")
async def test_student_cannot_access_admin_api(client, clean_test_users):
    email = _email("student-rbac")
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    response = await client.get(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio(loop_scope="session")
async def test_super_admin_can_access_admin_api(client, admin_token):
    response = await client.get(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200, response.text


@pytest.mark.asyncio(loop_scope="session")
async def test_account_deletion_revokes_refresh_session(client, clean_test_users):
    email = _email("delete-session")
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    access_token = login.json()["access_token"]
    refresh_token = login.json()["refresh_token"]

    deleted = await client.post(
        "/api/v1/users/me/delete",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert deleted.status_code == 200, deleted.text

    refreshed = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refreshed.status_code == 401
