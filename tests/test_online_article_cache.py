from datetime import UTC, datetime
from typing import cast

from redis.exceptions import ConnectionError as RedisConnectionError

from app.db.redis.client import RedisClient
from app.repositories.cache.online_article import RedisOnlineArticleCache
from app.repositories.cache.user import RedisUserCache
from app.schemas.article import ArticleDO, ArticleStatus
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


def sample_online_article(**overrides: object) -> ArticleDO:
    payload: dict[str, object] = {
        "id": 7,
        "title": "Hello",
        "content": "World",
        "status": ArticleStatus.PUBLISHED,
        "author_id": 3,
        "author_username": "alice",
        "created_at": datetime(2026, 9, 14, 3, 0, tzinfo=UTC),
        "updated_at": datetime(2026, 9, 14, 5, 0, tzinfo=UTC),
    }
    payload.update(overrides)
    return ArticleDO.model_validate(payload)


async def test_online_article_cache_uses_a_namespaced_key() -> None:
    redis = FakeRedis()
    cache = RedisOnlineArticleCache(cast(RedisClient, redis), ttl_seconds=60)
    article = sample_online_article()

    await cache.set(article)
    restored = await cache.get(7)

    assert redis.expirations == {"fasterapi:online-article:v1:7": 60}
    assert restored == article


async def test_online_article_cache_key_is_isolated_from_account_cache() -> None:
    redis = FakeRedis()
    article_cache = RedisOnlineArticleCache(cast(RedisClient, redis), ttl_seconds=60)
    user_cache = RedisUserCache(cast(RedisClient, redis), ttl_seconds=60)
    article = sample_online_article(id=7, content="online body")
    user = UserDO(
        id=7,
        username="alice",
        email="alice@example.com",
        is_active=True,
        created_at=datetime(2026, 8, 24, 8, 0, tzinfo=UTC),
    )

    await article_cache.set(article)
    await user_cache.set(user)

    assert await article_cache.get(7) == article
    assert await user_cache.get(7) == user
    assert "fasterapi:user:v1:7" in redis.values
    assert "fasterapi:online-article:v1:7" in redis.values
    assert redis.values["fasterapi:online-article:v1:7"] != redis.values["fasterapi:user:v1:7"]


async def test_invalid_online_article_snapshot_is_discarded_as_a_cache_miss() -> None:
    redis = FakeRedis()
    redis.values["fasterapi:online-article:v1:7"] = "not-json"
    cache = RedisOnlineArticleCache(cast(RedisClient, redis), ttl_seconds=60)

    restored = await cache.get(7)

    assert restored is None
    assert redis.values == {}


async def test_online_article_redis_failure_degrades_to_miss_and_no_op_writes() -> None:
    cache = RedisOnlineArticleCache(cast(RedisClient, UnavailableRedis()), ttl_seconds=60)
    article = sample_online_article()

    assert await cache.get(7) is None
    await cache.set(article)
    await cache.delete(7)


async def test_undecodable_online_article_snapshot_is_discarded_as_a_cache_miss() -> None:
    redis = UndecodableRedis()
    redis.values["fasterapi:online-article:v1:7"] = "unreadable"
    cache = RedisOnlineArticleCache(cast(RedisClient, redis), ttl_seconds=60)

    restored = await cache.get(7)

    assert restored is None
    assert redis.values == {}


async def test_deleting_online_article_cache_forgets_the_snapshot() -> None:
    redis = FakeRedis()
    cache = RedisOnlineArticleCache(cast(RedisClient, redis), ttl_seconds=60)
    article = sample_online_article()

    await cache.set(article)
    await cache.delete(7)

    assert await cache.get(7) is None
    assert redis.values == {}
