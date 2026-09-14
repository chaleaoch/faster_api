from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.refresh_token import RefreshToken
from app.schemas.auth import RefreshTokenRecord


class RefreshTokenDao:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, user_id: int, token_hash: str, expires_at: datetime) -> None:
        self._session.add(
            RefreshToken(
                token_hash=token_hash,
                user_id=user_id,
                expires_at=expires_at,
            ),
        )
        try:
            await self._session.commit()
        except Exception:
            await self._session.rollback()
            raise

    async def rotate(
        self,
        old_token_hash: str,
        new_token_hash: str,
        expires_at: datetime,
    ) -> RefreshTokenRecord | None:
        try:
            old = await self._usable_token(old_token_hash)
            if old is None:
                return None
            old.revoked_at = _naive_utc_now()
            new = RefreshToken(
                token_hash=new_token_hash,
                user_id=old.user_id,
                expires_at=expires_at,
            )
            self._session.add(new)
            await self._session.commit()
            await self._session.refresh(new)
            return RefreshTokenRecord.model_validate(new)
        except Exception:
            await self._session.rollback()
            raise

    async def revoke(self, token_hash: str) -> None:
        try:
            token = await self._token_by_hash(token_hash)
            if token is None or token.revoked_at is not None:
                return
            token.revoked_at = _naive_utc_now()
            await self._session.commit()
        except Exception:
            await self._session.rollback()
            raise

    async def _usable_token(self, token_hash: str) -> RefreshToken | None:
        token = await self._token_by_hash(token_hash)
        if token is None or token.revoked_at is not None:
            return None
        if token.expires_at <= _naive_utc_now():
            return None
        return token

    async def _token_by_hash(self, token_hash: str) -> RefreshToken | None:
        tokens = await self._session.scalars(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash),
        )
        return tokens.one_or_none()


def _naive_utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)
