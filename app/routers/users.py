from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.user import PasswordChange, UserOut, UserUpdate


router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get the currently authenticated user",
)
async def read_me(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    return user


@router.patch(
    "/me",
    response_model=UserOut,
    summary="Update own profile (first_name / last_name / patronymic / email)",
)
async def update_me(
    payload: UserUpdate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        return user

    repo = UserRepository(db)

    if "email" in updates and updates["email"] != user.email:
        existing = await repo.get_by_email(updates["email"])
        if existing is not None and existing.id != user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

    return await repo.update(user, updates)


@router.patch(
    "/me/password",
    summary="Change own password",
)
async def change_password(
    payload: PasswordChange,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    if not verify_password(payload.old_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wrong current password",
        )

    repo = UserRepository(db)
    await repo.update_password(user, hash_password(payload.new_password))
    return {"detail": "Password updated successfully"}


@router.delete(
    "/me",
    status_code=status.HTTP_200_OK,
    summary="Soft-delete own account (is_active=False) and logout",
)
async def delete_me(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    repo = UserRepository(db)
    await repo.soft_delete(user)
    return {"detail": "Account deactivated. Logged out."}
