from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.business_element import BusinessElement
    from app.models.role import Role


class AccessRule(Base):
    __tablename__ = "access_rules"
    __table_args__ = (
        UniqueConstraint("role_id", "element_id", name="uq_access_rule_role_element"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("roles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    element_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("business_elements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    read_all: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    create: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    update: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    update_all: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    delete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    delete_all: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    role: Mapped["Role"] = relationship(back_populates="access_rules")
    element: Mapped["BusinessElement"] = relationship(back_populates="access_rules")

    def __repr__(self) -> str:
        return (
            f"<AccessRule id={self.id} role_id={self.role_id} "
            f"element_id={self.element_id}>"
        )
