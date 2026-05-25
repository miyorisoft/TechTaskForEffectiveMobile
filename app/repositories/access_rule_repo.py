from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.access_rule import AccessRule
from app.models.business_element import BusinessElement


# Whitelist of boolean columns on AccessRule. Used to keep callers from
# accidentally setting arbitrary attributes via dict-style updates.
PERMISSION_FIELDS: frozenset[str] = frozenset(
    {"read", "read_all", "create", "update", "update_all", "delete", "delete_all"}
)


class AccessRuleRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, rule_id: uuid.UUID) -> AccessRule | None:
        return await self.db.scalar(
            select(AccessRule).where(AccessRule.id == rule_id)
        )

    async def list_all(self) -> list[AccessRule]:
        stmt = select(AccessRule).order_by(
            AccessRule.role_id, AccessRule.element_id
        )
        return list((await self.db.scalars(stmt)).all())

    async def get_by_role_and_element(
        self, role_id: uuid.UUID, element_id: uuid.UUID
    ) -> AccessRule | None:
        return await self.db.scalar(
            select(AccessRule).where(
                AccessRule.role_id == role_id,
                AccessRule.element_id == element_id,
            )
        )

    async def get_by_role_and_element_name(
        self, role_id: uuid.UUID, element_name: str
    ) -> AccessRule | None:
        # JOIN so the permission check stays a single round-trip
        stmt = (
            select(AccessRule)
            .join(BusinessElement, BusinessElement.id == AccessRule.element_id)
            .where(
                AccessRule.role_id == role_id,
                BusinessElement.name == element_name,
            )
        )
        return await self.db.scalar(stmt)

    async def upsert(
        self,
        role_id: uuid.UUID,
        element_id: uuid.UUID,
        permissions: dict[str, bool],
    ) -> AccessRule:
        rule = await self.get_by_role_and_element(role_id, element_id)
        if rule is None:
            rule = AccessRule(role_id=role_id, element_id=element_id)
            self.db.add(rule)
        for key, value in permissions.items():
            if key in PERMISSION_FIELDS:
                setattr(rule, key, bool(value))
        await self.db.commit()
        await self.db.refresh(rule)
        return rule

    async def update_by_id(
        self, rule_id: uuid.UUID, fields: dict[str, Any]
    ) -> AccessRule | None:
        rule = await self.get_by_id(rule_id)
        if rule is None:
            return None
        for key, value in fields.items():
            if key in PERMISSION_FIELDS and value is not None:
                setattr(rule, key, bool(value))
        await self.db.commit()
        await self.db.refresh(rule)
        return rule
