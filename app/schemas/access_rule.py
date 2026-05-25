from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict


class AccessRuleBase(BaseModel):
    read: bool = False
    read_all: bool = False
    create: bool = False
    update: bool = False
    update_all: bool = False
    delete: bool = False
    delete_all: bool = False


class AccessRuleIn(AccessRuleBase):
    """Payload for POST /admin/rules — upsert by (role_id, element_id)."""

    role_id: uuid.UUID
    element_id: uuid.UUID


class AccessRuleUpdate(BaseModel):
    """Payload for PATCH /admin/rules/{rule_id} — partial boolean update."""

    read: bool | None = None
    read_all: bool | None = None
    create: bool | None = None
    update: bool | None = None
    update_all: bool | None = None
    delete: bool | None = None
    delete_all: bool | None = None

    model_config = ConfigDict(extra="forbid")


class AccessRuleOut(AccessRuleBase):
    id: uuid.UUID
    role_id: uuid.UUID
    element_id: uuid.UUID

    model_config = ConfigDict(from_attributes=True)
