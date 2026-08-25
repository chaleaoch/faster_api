from typing import Protocol, cast

from redis.asyncio import Redis

from app.core.config import Settings


class RedisClient(Protocol):
    async def get(self, key: str) -> str | bytes | None: ...

    async def set(self, key: str, value: str, *, ex: int) -> object: ...

    async def delete(self, key: str) -> int: ...

    async def aclose(self) -> None: ...


def create_redis_client(settings: Settings) -> RedisClient:
    return cast(
        RedisClient,
        Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=settings.redis_connect_timeout_seconds,
            socket_timeout=settings.redis_socket_timeout_seconds,
        ),
    )
