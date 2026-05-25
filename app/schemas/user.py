from __future__ import annotations

import re
import uuid
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


_UPPERCASE_RE = re.compile(r"[A-Z]")
_DIGIT_RE = re.compile(r"[0-9]")


def validate_password_strength(v: str) -> str:
    if len(v) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if not _UPPERCASE_RE.search(v):
        raise ValueError("Password must contain at least one uppercase letter")
    if not _DIGIT_RE.search(v):
        raise ValueError("Password must contain at least one digit")
    return v


class UserBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    patronymic: str | None = Field(default=None, max_length=100)
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(..., max_length=128)
    password_confirm: str = Field(..., max_length=128)

    @field_validator("password")
    @classmethod
    def _validate_password(cls, v: str) -> str:
        return validate_password_strength(v)


class UserUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    patronymic: str | None = Field(default=None, max_length=100)
    email: EmailStr | None = None

    model_config = ConfigDict(extra="forbid")


class PasswordChange(BaseModel):
    old_password: str = Field(..., min_length=1)
    new_password: str = Field(..., max_length=128)
    new_password_confirm: str = Field(..., max_length=128)

    model_config = ConfigDict(extra="forbid")

    @field_validator("new_password")
    @classmethod
    def _validate_new_password(cls, v: str) -> str:
        return validate_password_strength(v)

    @model_validator(mode="after")
    def _passwords_match(self) -> "PasswordChange":
        if self.new_password != self.new_password_confirm:
            raise ValueError("New passwords do not match")
        return self


class UserOut(BaseModel):
    id: uuid.UUID
    first_name: str
    last_name: str
    patronymic: str | None
    email: EmailStr
    is_active: bool
    role_id: uuid.UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
