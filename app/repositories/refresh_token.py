from datetime import datetime

from app.repositories.dao.refresh_token import RefreshTokenDao
from app.schemas.auth import RefreshTokenRecord


class RefreshTokenRepository:
    def __init__(self, dao: RefreshTokenDao) -> None:
        self._dao = dao

    async def add(self, user_id: int, token_hash: str, expires_at: datetime) -> None:
        await self._dao.add(user_id, token_hash, expires_at)

    async def rotate(
        self,
        old_token_hash: str,
        new_token_hash: str,
        expires_at: datetime,
    ) -> RefreshTokenRecord | None:
        return await self._dao.rotate(old_token_hash, new_token_hash, expires_at)

    async def revoke(self, token_hash: str) -> None:
        await self._dao.revoke(token_hash)
