from __future__ import annotations

from httpx import AsyncClient


USER_PAYLOAD: dict[str, str | None] = {
    "first_name": "Test",
    "last_name": "User",
    "patronymic": None,
    "email": "newuser@test.com",
    "password": "Password1!",
    "password_confirm": "Password1!",
}


async def test_register_success(client: AsyncClient) -> None:
    r = await client.post("/auth/register", json=USER_PAYLOAD)
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["email"] == USER_PAYLOAD["email"]
    assert data["first_name"] == USER_PAYLOAD["first_name"]
    assert data["is_active"] is True
    assert "id" in data and "role_id" in data
    assert "hashed_password" not in data and "password" not in data


async def test_register_duplicate_email(client: AsyncClient) -> None:
    r1 = await client.post("/auth/register", json=USER_PAYLOAD)
    assert r1.status_code == 201, r1.text

    r2 = await client.post("/auth/register", json=USER_PAYLOAD)
    assert r2.status_code == 400
    assert "registered" in r2.json()["detail"].lower()


async def test_login_success(client: AsyncClient) -> None:
    await client.post("/auth/register", json=USER_PAYLOAD)

    r = await client.post(
        "/auth/login",
        json={"email": USER_PAYLOAD["email"], "password": USER_PAYLOAD["password"]},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str) and len(body["access_token"]) > 20


async def test_login_wrong_password(client: AsyncClient) -> None:
    await client.post("/auth/register", json=USER_PAYLOAD)

    r = await client.post(
        "/auth/login",
        json={"email": USER_PAYLOAD["email"], "password": "WrongPassword!"},
    )
    assert r.status_code == 401


async def test_me_unauthorized(client: AsyncClient) -> None:
    r = await client.get("/users/me")
    assert r.status_code == 401


async def test_soft_delete(client: AsyncClient) -> None:
    await client.post("/auth/register", json=USER_PAYLOAD)

    login = await client.post(
        "/auth/login",
        json={"email": USER_PAYLOAD["email"], "password": USER_PAYLOAD["password"]},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.delete("/users/me", headers=headers)
    assert r.status_code == 200

    relogin = await client.post(
        "/auth/login",
        json={"email": USER_PAYLOAD["email"], "password": USER_PAYLOAD["password"]},
    )
    assert relogin.status_code == 401
    assert "disabled" in relogin.json()["detail"].lower()
