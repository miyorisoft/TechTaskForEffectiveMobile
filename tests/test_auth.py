from __future__ import annotations

from collections import Counter

from httpx import AsyncClient


USER_PAYLOAD: dict[str, str | None] = {
    "first_name": "Test",
    "last_name": "User",
    "patronymic": None,
    "email": "newuser@test.com",
    "password": "Password1!",
    "password_confirm": "Password1!",
}


async def _login_token(client: AsyncClient, email: str, password: str) -> str:
    r = await client.post(
        "/auth/login", json={"email": email, "password": password}
    )
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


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
    token = await _login_token(
        client, USER_PAYLOAD["email"], USER_PAYLOAD["password"]
    )
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.delete("/users/me", headers=headers)
    assert r.status_code == 200

    relogin = await client.post(
        "/auth/login",
        json={"email": USER_PAYLOAD["email"], "password": USER_PAYLOAD["password"]},
    )
    assert relogin.status_code == 401
    assert "disabled" in relogin.json()["detail"].lower()


async def test_change_password(client: AsyncClient) -> None:
    await client.post("/auth/register", json=USER_PAYLOAD)
    token = await _login_token(
        client, USER_PAYLOAD["email"], USER_PAYLOAD["password"]
    )
    headers = {"Authorization": f"Bearer {token}"}

    new_password = "NewPass99!"
    r = await client.patch(
        "/users/me/password",
        headers=headers,
        json={
            "old_password": USER_PAYLOAD["password"],
            "new_password": new_password,
            "new_password_confirm": new_password,
        },
    )
    assert r.status_code == 200, r.text
    assert "updated" in r.json()["detail"].lower()

    # old password no longer works
    old = await client.post(
        "/auth/login",
        json={"email": USER_PAYLOAD["email"], "password": USER_PAYLOAD["password"]},
    )
    assert old.status_code == 401

    # new one does
    new = await client.post(
        "/auth/login",
        json={"email": USER_PAYLOAD["email"], "password": new_password},
    )
    assert new.status_code == 200


async def test_wrong_old_password(client: AsyncClient) -> None:
    await client.post("/auth/register", json=USER_PAYLOAD)
    token = await _login_token(
        client, USER_PAYLOAD["email"], USER_PAYLOAD["password"]
    )
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.patch(
        "/users/me/password",
        headers=headers,
        json={
            "old_password": "WrongPass1!",
            "new_password": "Brandnew1!",
            "new_password_confirm": "Brandnew1!",
        },
    )
    assert r.status_code == 400
    assert "wrong" in r.json()["detail"].lower()


async def test_forbidden_post_products(client: AsyncClient) -> None:
    token = await _login_token(client, "user@test.com", "User1234!")

    r = await client.post(
        "/products", headers={"Authorization": f"Bearer {token}"}
    )
    assert r.status_code == 403


async def test_admin_update_rule(client: AsyncClient) -> None:
    token = await _login_token(client, "admin@test.com", "Admin1234!")
    headers = {"Authorization": f"Bearer {token}"}

    rules = (await client.get("/admin/rules", headers=headers)).json()

    # guest is the only role with a single rule in the seed (guest/products)
    counts = Counter(r["role_id"] for r in rules)
    guest_role_id = next(rid for rid, c in counts.items() if c == 1)
    guest_products = next(r for r in rules if r["role_id"] == guest_role_id)
    assert guest_products["create"] is False  # baseline from seed

    r = await client.patch(
        f"/admin/rules/{guest_products['id']}",
        headers=headers,
        json={"create": True},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["create"] is True
    assert body["id"] == guest_products["id"]
