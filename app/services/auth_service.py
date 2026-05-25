from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.role import Role
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import LoginIn
from app.schemas.user import UserCreate


DEFAULT_ROLE_NAME = "user"


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repo = UserRepository(db)

    async def register(self, payload: UserCreate) -> User:
        if payload.password != payload.password_confirm:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwords do not match",
            )

        existing = await self.user_repo.get_by_email(payload.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        role = await self.db.scalar(
            select(Role).where(Role.name == DEFAULT_ROLE_NAME)
        )
        if role is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=(
                    f"Default role '{DEFAULT_ROLE_NAME}' is missing. "
                    "Run database seed."
                ),
            )

        user = User(
            first_name=payload.first_name,
            last_name=payload.last_name,
            patronymic=payload.patronymic,
            email=payload.email,
            hashed_password=hash_password(payload.password),
            role_id=role.id,
            is_active=True,
        )
        return await self.user_repo.create(user)

    async def login(self, payload: LoginIn) -> str:
        user = await self.user_repo.get_by_email(payload.email)
        if user is None or not verify_password(
            payload.password, user.hashed_password
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is disabled",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return create_access_token(user.id)
