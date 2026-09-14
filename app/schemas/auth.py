from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.user import Username


class LoginRequest(BaseModel):
    username: Username
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class CurrentAccount(BaseModel):
    id: int


class RefreshTokenRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    token_hash: str
    expires_at: datetime
    revoked_at: datetime | None = None
