import logging
from typing import Protocol

from pydantic import ValidationError
from redis.exceptions import RedisError

from app.db.redis.client import RedisClient
from app.schemas.user import UserDO

logger = logging.getLogger(__name__)


class UserCache(Protocol):
    async def get(self, user_id: int) -> UserDO | None: ...

    async def set(self, user: UserDO) -> None: ...

    async def delete(self, user_id: int) -> None: ...


class NullUserCache:
    async def get(self, user_id: int) -> None:
        return None

    async def set(self, user: UserDO) -> None:
        return None

    async def delete(self, user_id: int) -> None:
        return None


class RedisUserCache:
    key_prefix = "fasterapi:user:v1"

    def __init__(self, client: RedisClient, *, ttl_seconds: int) -> None:
        self._client = client
        self._ttl_seconds = ttl_seconds

    async def get(self, user_id: int) -> UserDO | None:
        key = self._key(user_id)
        try:
            value = await self._client.get(key)
        except UnicodeError:
            logger.warning("Undecodable Redis user cache entry", extra={"user_id": user_id})
            await self.delete(user_id)
            return None
        except RedisError:
            logger.exception("Redis user cache read failed", extra={"user_id": user_id})
            return None
        if value is None:
            return None
        try:
            return UserDO.model_validate_json(value)
        except ValidationError:
            logger.warning("Invalid Redis user cache entry", extra={"user_id": user_id})
            await self.delete(user_id)
            return None

    async def set(self, user: UserDO) -> None:
        try:
            await self._client.set(
                self._key(user.id),
                user.model_dump_json(),
                ex=self._ttl_seconds,
            )
        except RedisError:
            logger.exception("Redis user cache write failed", extra={"user_id": user.id})

    async def delete(self, user_id: int) -> None:
        try:
            await self._client.delete(self._key(user_id))
        except RedisError:
            logger.exception("Redis user cache delete failed", extra={"user_id": user_id})

    @classmethod
    def _key(cls, user_id: int) -> str:
        return f"{cls.key_prefix}:{user_id}"
