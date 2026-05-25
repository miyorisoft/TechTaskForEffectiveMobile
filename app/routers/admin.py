from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, require_permission
from app.repositories.access_rule_repo import AccessRuleRepository
from app.schemas.access_rule import (
    AccessRuleIn,
    AccessRuleOut,
    AccessRuleUpdate,
)


router = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/rules",
    response_model=list[AccessRuleOut],
    dependencies=[Depends(require_permission("rules", "read_all"))],
    summary="List all access rules",
)
async def list_rules(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[AccessRuleOut]:
    repo = AccessRuleRepository(db)
    rules = await repo.list_all()
    return [AccessRuleOut.model_validate(r) for r in rules]


@router.post(
    "/rules",
    response_model=AccessRuleOut,
    dependencies=[Depends(require_permission("rules", "create"))],
    summary="Create or update a rule for (role_id, element_id)",
)
async def upsert_rule(
    payload: AccessRuleIn,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AccessRuleOut:
    repo = AccessRuleRepository(db)
    permissions = payload.model_dump(exclude={"role_id", "element_id"})
    rule = await repo.upsert(
        role_id=payload.role_id,
        element_id=payload.element_id,
        permissions=permissions,
    )
    return AccessRuleOut.model_validate(rule)


@router.patch(
    "/rules/{rule_id}",
    response_model=AccessRuleOut,
    dependencies=[Depends(require_permission("rules", "update_all"))],
    summary="Patch boolean permissions on an existing rule",
)
async def patch_rule(
    rule_id: uuid.UUID,
    payload: AccessRuleUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AccessRuleOut:
    repo = AccessRuleRepository(db)
    fields = payload.model_dump(exclude_unset=True)
    if not fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update",
        )

    rule = await repo.update_by_id(rule_id, fields)
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Access rule not found",
        )
    return AccessRuleOut.model_validate(rule)
