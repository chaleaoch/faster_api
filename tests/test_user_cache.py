from datetime import UTC, datetime
from typing import cast

from redis.exceptions import ConnectionError as RedisConnectionError

from app.db.redis.client import RedisClient
from app.repositories.cache.user import RedisUserCache
from app.schemas.user import UserDO


class FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.expirations: dict[str, int] = {}

    async def get(self, key: str) -> str | None:
        return self.values.get(key)

    async def set(self, key: str, value: str, *, ex: int) -> bool:
        self.values[key] = value
        self.expirations[key] = ex
        return True

    async def delete(self, key: str) -> int:
        return int(self.values.pop(key, None) is not None)


class UnavailableRedis:
    async def get(self, key: str) -> str:
        raise RedisConnectionError("redis unavailable")

    async def set(self, key: str, value: str, *, ex: int) -> bool:
        raise RedisConnectionError("redis unavailable")

    async def delete(self, key: str) -> int:
        raise RedisConnectionError("redis unavailable")


class UndecodableRedis(FakeRedis):
    async def get(self, key: str) -> str:
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")


async def test_user_cache_stores_a_versioned_json_snapshot_with_ttl() -> None:
    redis = FakeRedis()
    cache = RedisUserCache(cast(RedisClient, redis), ttl_seconds=60)
    user = UserDO(
        id=7,
        username="alice",
        email="alice@example.com",
        is_active=True,
        created_at=datetime(2026, 8, 24, 8, 0, tzinfo=UTC),
    )

    await cache.set(user)
    restored_user = await cache.get(7)

    assert redis.expirations == {"fasterapi:user:v1:7": 60}
    assert restored_user == user


async def test_invalid_cached_snapshot_is_discarded_as_a_cache_miss() -> None:
    redis = FakeRedis()
    redis.values["fasterapi:user:v1:7"] = "not-json"
    cache = RedisUserCache(cast(RedisClient, redis), ttl_seconds=60)

    restored_user = await cache.get(7)

    assert restored_user is None
    assert redis.values == {}


async def test_redis_failure_degrades_to_miss_and_no_op_writes() -> None:
    cache = RedisUserCache(cast(RedisClient, UnavailableRedis()), ttl_seconds=60)
    user = UserDO(
        id=7,
        username="alice",
        email="alice@example.com",
        is_active=True,
        created_at=datetime(2026, 8, 24, 8, 0, tzinfo=UTC),
    )

    assert await cache.get(7) is None
    await cache.set(user)
    await cache.delete(7)


async def test_undecodable_cached_snapshot_is_discarded_as_a_cache_miss() -> None:
    redis = UndecodableRedis()
    redis.values["fasterapi:user:v1:7"] = "unreadable"
    cache = RedisUserCache(cast(RedisClient, redis), ttl_seconds=60)

    restored_user = await cache.get(7)

    assert restored_user is None
    assert redis.values == {}
