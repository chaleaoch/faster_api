import logging
from typing import Protocol

from pydantic import ValidationError
from redis.exceptions import RedisError

from app.db.redis.client import RedisClient
from app.schemas.article import ArticleDO

logger = logging.getLogger(__name__)


class OnlineArticleCache(Protocol):
    async def get(self, article_id: int) -> ArticleDO | None: ...

    async def set(self, article: ArticleDO) -> None: ...

    async def delete(self, article_id: int) -> None: ...


class NullOnlineArticleCache:
    async def get(self, article_id: int) -> None:
        return None

    async def set(self, article: ArticleDO) -> None:
        return None

    async def delete(self, article_id: int) -> None:
        return None


class RedisOnlineArticleCache:
    key_prefix = "fasterapi:online-article:v1"

    def __init__(self, client: RedisClient, *, ttl_seconds: int) -> None:
        self._client = client
        self._ttl_seconds = ttl_seconds

    async def get(self, article_id: int) -> ArticleDO | None:
        key = self._key(article_id)
        try:
            value = await self._client.get(key)
        except UnicodeError:
            logger.warning(
                "Undecodable Redis online article cache entry",
                extra={"article_id": article_id},
            )
            await self.delete(article_id)
            return None
        except RedisError:
            logger.exception(
                "Redis online article cache read failed",
                extra={"article_id": article_id},
            )
            return None
        if value is None:
            return None
        try:
            return ArticleDO.model_validate_json(value)
        except ValidationError:
            logger.warning(
                "Invalid Redis online article cache entry",
                extra={"article_id": article_id},
            )
            await self.delete(article_id)
            return None

    async def set(self, article: ArticleDO) -> None:
        try:
            await self._client.set(
                self._key(article.id),
                article.model_dump_json(),
                ex=self._ttl_seconds,
            )
        except RedisError:
            logger.exception(
                "Redis online article cache write failed",
                extra={"article_id": article.id},
            )

    async def delete(self, article_id: int) -> None:
        try:
            await self._client.delete(self._key(article_id))
        except RedisError:
            logger.exception(
                "Redis online article cache delete failed",
                extra={"article_id": article_id},
            )

    @classmethod
    def _key(cls, article_id: int) -> str:
        return f"{cls.key_prefix}:{article_id}"
