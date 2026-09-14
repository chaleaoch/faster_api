from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    StringConstraints,
    model_validator,
)

Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=50,
    ),
]


def limit_password_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("password must contain at most 72 bytes")
    return value


Password = Annotated[
    str,
    StringConstraints(min_length=8, max_length=72),
    AfterValidator(limit_password_bytes),
]


def normalize_email(value: object) -> object:
    if isinstance(value, str):
        return value.strip().lower()
    return value


def limit_email_length(value: EmailStr) -> EmailStr:
    if len(str(value)) > 255:
        raise ValueError("email must contain at most 255 characters")
    return value


NormalizedEmail = Annotated[
    EmailStr,
    BeforeValidator(normalize_email),
    AfterValidator(limit_email_length),
]


class UserCreate(BaseModel):
    username: Username
    email: NormalizedEmail
    password: Password
    is_active: bool = True


class UserUpdate(BaseModel):
    username: Username | None = None
    email: NormalizedEmail | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def reject_explicit_nulls(self) -> "UserUpdate":
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class UserDO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    is_active: bool
    created_at: datetime


class AccountCredentials(BaseModel):
    id: int
    username: str
    password_hash: str
    is_active: bool


UserResponse = UserDO


class UserPage(BaseModel):
    items: list[UserResponse]
    total: int
    offset: int
    limit: int
