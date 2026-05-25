from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.access_rule_repo import (
    PERMISSION_FIELDS,
    AccessRuleRepository,
)


class AccessService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.rule_repo = AccessRuleRepository(db)

    async def check(self, user: User, element: str, action: str) -> bool:
        # Deny-by-default: unknown action OR no rule for (role, element) → False.
        if action not in PERMISSION_FIELDS:
            return False

        rule = await self.rule_repo.get_by_role_and_element_name(
            user.role_id, element
        )
        if rule is None:
            return False

        return bool(getattr(rule, action, False))
