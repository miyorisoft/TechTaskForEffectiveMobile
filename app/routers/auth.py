from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.auth import LoginIn, TokenOut
from app.schemas.user import UserCreate, UserOut
from app.services.auth_service import AuthService


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user (default role: user)",
)
async def register(
    payload: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    service = AuthService(db)
    return await service.register(payload)


@router.post(
    "/login",
    response_model=TokenOut,
    summary="Login with email + password, returns a JWT access token",
)
async def login(
    payload: LoginIn,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenOut:
    service = AuthService(db)
    token = await service.login(payload)
    return TokenOut(access_token=token, token_type="bearer")


@router.post(
    "/logout",
    summary="Stateless logout (client must discard the token)",
)
async def logout(
    _user: Annotated[User, Depends(get_current_user)],
) -> dict[str, str]:
    return {"detail": "Logged out"}
