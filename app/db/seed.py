"""Idempotent database seeding.

    python -m app.db.seed
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.db.base import AsyncSessionLocal
from app.models.access_rule import AccessRule
from app.models.business_element import BusinessElement
from app.models.role import Role
from app.models.user import User


log = logging.getLogger("seed")
logging.basicConfig(level=logging.INFO, format="[seed] %(message)s")


ROLES: list[tuple[str, str]] = [
    ("admin", "Full access to every business element"),
    ("manager", "Read/create/update on products and orders"),
    ("user", "Read products and orders only"),
    ("guest", "Read-only access to products"),
]

ELEMENTS: list[tuple[str, str]] = [
    ("users", "User accounts"),
    ("products", "Product catalog"),
    ("orders", "Customer orders"),
    ("shops", "Physical/online shops"),
    ("rules", "Access rules administration"),
]


ALL_TRUE: dict[str, bool] = {
    "read": True,
    "read_all": True,
    "create": True,
    "update": True,
    "update_all": True,
    "delete": True,
    "delete_all": True,
}

ALL_FALSE: dict[str, bool] = {k: False for k in ALL_TRUE}


def _perms(**overrides: bool) -> dict[str, bool]:
    return {**ALL_FALSE, **overrides}


# (role_name, element_name, permissions)
RULES: list[tuple[str, str, dict[str, bool]]] = [
    *[("admin", el, dict(ALL_TRUE)) for el, _ in ELEMENTS],
    ("manager", "products", _perms(read=True, read_all=True, create=True, update=True)),
    ("manager", "orders", _perms(read=True, read_all=True, create=True, update=True)),
    ("user", "products", _perms(read=True)),
    ("user", "orders", _perms(read=True)),
    ("guest", "products", _perms(read=True)),
]


USERS: list[dict[str, Any]] = [
    {
        "email": "admin@test.com",
        "password": "Admin1234!",
        "first_name": "Ada",
        "last_name": "Admin",
        "patronymic": None,
        "role_name": "admin",
    },
    {
        "email": "manager@test.com",
        "password": "Manager1!",
        "first_name": "Max",
        "last_name": "Manager",
        "patronymic": None,
        "role_name": "manager",
    },
    {
        "email": "user@test.com",
        "password": "User1234!",
        "first_name": "Ula",
        "last_name": "User",
        "patronymic": None,
        "role_name": "user",
    },
]


async def _ensure_role(db: AsyncSession, name: str, description: str) -> Role:
    role = await db.scalar(select(Role).where(Role.name == name))
    if role is None:
        role = Role(name=name, description=description)
        db.add(role)
        await db.flush()
        log.info("role: %s", name)
    return role


async def _ensure_element(
    db: AsyncSession, name: str, description: str
) -> BusinessElement:
    element = await db.scalar(
        select(BusinessElement).where(BusinessElement.name == name)
    )
    if element is None:
        element = BusinessElement(name=name, description=description)
        db.add(element)
        await db.flush()
        log.info("element: %s", name)
    return element


async def _ensure_rule(
    db: AsyncSession,
    role: Role,
    element: BusinessElement,
    permissions: dict[str, bool],
) -> AccessRule:
    rule = await db.scalar(
        select(AccessRule).where(
            AccessRule.role_id == role.id,
            AccessRule.element_id == element.id,
        )
    )
    if rule is None:
        rule = AccessRule(role_id=role.id, element_id=element.id, **permissions)
        db.add(rule)
        log.info("rule: %s/%s", role.name, element.name)
    else:
        # re-sync flags if the canonical policy in this file changed
        for key, value in permissions.items():
            if getattr(rule, key) != value:
                setattr(rule, key, value)
                log.info("rule updated: %s/%s.%s -> %s", role.name, element.name, key, value)
    await db.flush()
    return rule


async def _ensure_user(
    db: AsyncSession,
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    patronymic: str | None,
    role: Role,
) -> User:
    user = await db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            email=email,
            hashed_password=hash_password(password),
            first_name=first_name,
            last_name=last_name,
            patronymic=patronymic,
            role_id=role.id,
            is_active=True,
        )
        db.add(user)
        await db.flush()
        log.info("user: %s (%s)", email, role.name)
    return user


async def seed() -> None:
    print("Seeding database...")
    async with AsyncSessionLocal() as db:
        print("  - roles & business elements")
        roles = {name: await _ensure_role(db, name, desc) for name, desc in ROLES}
        elements = {
            name: await _ensure_element(db, name, desc) for name, desc in ELEMENTS
        }

        print("  - access rules")
        for role_name, element_name, perms in RULES:
            await _ensure_rule(db, roles[role_name], elements[element_name], perms)

        print("  - test users")
        for u in USERS:
            await _ensure_user(
                db,
                email=u["email"],
                password=u["password"],
                first_name=u["first_name"],
                last_name=u["last_name"],
                patronymic=u["patronymic"],
                role=roles[u["role_name"]],
            )

        await db.commit()
    print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(seed())
