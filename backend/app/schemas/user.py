from uuid import UUID
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, EmailStr, field_validator

PublicRole = Literal["STUDENT", "QS_PROFESSIONAL", "CONTRACTOR"]


def _normalize_email(value: object) -> object:
    if isinstance(value, str):
        return value.strip().lower()
    return value


def _normalize_optional_text(value: object) -> object:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return value


class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str | None = None
    organization: str | None = None
    # Public registration must never self-assign ADMIN; admin accounts are
    # provisioned directly by an operator.
    role: PublicRole = "QS_PROFESSIONAL"

    _email_whitespace = field_validator("email", mode="before")(_normalize_email)
    _full_name_whitespace = field_validator("full_name", mode="before")(
        _normalize_optional_text
    )
    _organization_whitespace = field_validator("organization", mode="before")(
        _normalize_optional_text
    )

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        # Keep sign-up approachable: length plus a letter and a number.
        # Composition rules (uppercase/specials) mainly push people toward
        # predictable substitutions and abandoned registrations.
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not any(ch.isalpha() for ch in v):
            raise ValueError("Password must contain at least one letter")
        if not any(ch.isdigit() for ch in v):
            raise ValueError("Password must contain at least one number")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str

    _email_whitespace = field_validator("email", mode="before")(_normalize_email)


class UserOut(BaseModel):
    id: UUID
    email: str
    full_name: str | None
    organization: str | None
    role: str
    preferred_language: str
    email_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
