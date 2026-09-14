from datetime import UTC, datetime
from typing import cast

from app.repositories.cache.online_article import OnlineArticleCache
from app.repositories.dao.online_article import OnlineArticleDao
from app.repositories.online_article import OnlineArticleRepository
from app.schemas.article import ArticleDO, ArticleStatus


def sample_article(**overrides: object) -> ArticleDO:
    payload: dict[str, object] = {
        "id": 8,
        "title": "Hello",
        "content": "database body",
        "status": ArticleStatus.PUBLISHED,
        "author_id": 7,
        "author_username": "alice",
        "created_at": datetime(2026, 9, 14, 3, 0, tzinfo=UTC),
        "updated_at": datetime(2026, 9, 14, 5, 0, tzinfo=UTC),
    }
    payload.update(overrides)
    return ArticleDO.model_validate(payload)


class CacheHit:
    async def get(self, article_id: int) -> ArticleDO | None:
        return sample_article(
            id=article_id,
            content="cached body",
            title="Cached",
        )

    async def set(self, article: ArticleDO) -> None:
        raise AssertionError("cache hit must not write through to cache")

    async def delete(self, article_id: int) -> None:
        return None


class DaoMustNotBeRead:
    async def get_published(self, article_id: int) -> ArticleDO | None:
        raise AssertionError("cache hit must not require a database result")

    async def list_published(self, *, offset: int, limit: int) -> tuple[list[ArticleDO], int]:
        raise AssertionError("list must not use this dao")


class CacheMiss:
    def __init__(self) -> None:
        self.stored_article: ArticleDO | None = None
        self.deleted_article_ids: list[int] = []

    async def get(self, article_id: int) -> None:
        return None

    async def set(self, article: ArticleDO) -> None:
        self.stored_article = article

    async def delete(self, article_id: int) -> None:
        self.deleted_article_ids.append(article_id)


class DaoWithOnline:
    def __init__(self, article: ArticleDO | None = None) -> None:
        self.article = article or sample_article()

    async def get_published(self, article_id: int) -> ArticleDO | None:
        return self.article

    async def list_published(self, *, offset: int, limit: int) -> tuple[list[ArticleDO], int]:
        return [self.article], 1


class MissingOnlineDao:
    async def get_published(self, article_id: int) -> None:
        return None


def make_repository(dao: object, cache: object) -> OnlineArticleRepository:
    return OnlineArticleRepository(
        cast(OnlineArticleDao, dao),
        cast(OnlineArticleCache, cache),
    )


async def test_online_article_detail_can_be_returned_from_cache() -> None:
    repository = make_repository(DaoMustNotBeRead(), CacheHit())

    article = await repository.get_by_id(7)

    assert article is not None
    assert article.id == 7
    assert article.content == "cached body"


async def test_online_article_cache_miss_reads_and_caches_database_result() -> None:
    cache = CacheMiss()
    repository = make_repository(DaoWithOnline(), cache)

    article = await repository.get_by_id(8)

    assert article == sample_article()
    assert cache.stored_article == sample_article()


async def test_missing_online_article_is_not_negative_cached() -> None:
    cache = CacheMiss()
    repository = make_repository(MissingOnlineDao(), cache)

    article = await repository.get_by_id(404)

    assert article is None
    assert cache.stored_article is None


async def test_list_online_articles_does_not_touch_cache() -> None:
    cache = CacheMiss()
    repository = make_repository(DaoWithOnline(), cache)

    articles, total = await repository.list(offset=0, limit=20)

    assert total == 1
    assert articles[0].content == "database body"
    assert cache.stored_article is None
