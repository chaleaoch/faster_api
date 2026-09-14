from datetime import UTC, datetime
from typing import cast

import pytest

from app.repositories.cache.online_article import OnlineArticleCache
from app.repositories.dao.making_article import MakingArticleDao
from app.repositories.dao.online_article import OnlineArticleDao
from app.repositories.making_article import MakingArticleRepository
from app.repositories.online_article import OnlineArticleRepository
from app.schemas.article import ArticleCreate, ArticleDO, ArticleStatus, ArticleUpdate


def sample_article(**overrides: object) -> ArticleDO:
    payload: dict[str, object] = {
        "id": 3,
        "title": "Hello",
        "content": "World",
        "status": ArticleStatus.PUBLISHED,
        "author_id": 7,
        "author_username": "alice",
        "created_at": datetime(2026, 9, 14, 3, 0, tzinfo=UTC),
        "updated_at": datetime(2026, 9, 14, 5, 0, tzinfo=UTC),
    }
    payload.update(overrides)
    return ArticleDO.model_validate(payload)


class RecordingCache:
    def __init__(self, existing: ArticleDO | None = None) -> None:
        self.stored_article = existing
        self.set_calls: list[ArticleDO] = []
        self.deleted_article_ids: list[int] = []

    async def get(self, article_id: int) -> ArticleDO | None:
        return self.stored_article

    async def set(self, article: ArticleDO) -> None:
        self.set_calls.append(article)
        self.stored_article = article

    async def delete(self, article_id: int) -> None:
        self.deleted_article_ids.append(article_id)
        self.stored_article = None


class PublishingDao:
    def __init__(self, article: ArticleDO | None) -> None:
        self.article = article

    async def publish(self, article_id: int, author_id: int) -> ArticleDO | None:
        return self.article


class SavingDao:
    async def save(
        self,
        article_id: int,
        author_id: int,
        article_data: ArticleUpdate,
    ) -> ArticleDO:
        return sample_article(
            status=ArticleStatus.UNPUBLISHED,
            title=article_data.title or "Next",
            content=article_data.content or "Edited",
        )

    async def add(self, author_id: int, article_data: ArticleCreate) -> ArticleDO:
        return sample_article(
            status=ArticleStatus.UNPUBLISHED,
            title=article_data.title,
            content=article_data.content,
        )


class FailingPublishDao:
    async def publish(self, article_id: int, author_id: int) -> ArticleDO:
        raise RuntimeError("commit failed")


def make_repository(dao: object, cache: object) -> MakingArticleRepository:
    return MakingArticleRepository(
        cast(MakingArticleDao, dao),
        cast(OnlineArticleCache, cache),
    )


async def test_successful_publish_remembers_published_snapshot() -> None:
    cache = RecordingCache()
    published = sample_article()
    repository = make_repository(PublishingDao(published), cache)

    article = await repository.publish(3, 7)

    assert article == published
    assert cache.set_calls == [published]
    assert cache.deleted_article_ids == []


async def test_publish_does_not_cache_when_making_copy_is_missing() -> None:
    cache = RecordingCache()
    repository = make_repository(PublishingDao(None), cache)

    article = await repository.publish(3, 8)

    assert article is None
    assert cache.set_calls == []
    assert cache.deleted_article_ids == []


async def test_failed_publish_does_not_cache_a_snapshot() -> None:
    cache = RecordingCache()
    repository = make_repository(FailingPublishDao(), cache)

    with pytest.raises(RuntimeError, match="commit failed"):
        await repository.publish(3, 7)

    assert cache.set_calls == []
    assert cache.deleted_article_ids == []


async def test_saving_a_making_copy_does_not_update_published_cache() -> None:
    cached = sample_article(content="published body")
    cache = RecordingCache(existing=cached)
    repository = make_repository(SavingDao(), cache)

    article = await repository.save(3, 7, ArticleUpdate(title="Next", content="Edited"))

    assert article is not None
    assert article.content == "Edited"
    assert article.status is ArticleStatus.UNPUBLISHED
    assert cache.set_calls == []
    assert cache.deleted_article_ids == []
    assert cache.stored_article == cached


class HidingDao:
    def __init__(self, article: ArticleDO | None) -> None:
        self.article = article

    async def hide(self, article_id: int, author_id: int) -> ArticleDO | None:
        return self.article


class FailingHideDao:
    async def hide(self, article_id: int, author_id: int) -> ArticleDO:
        raise RuntimeError("commit failed")


class HiddenOnlineDao:
    async def get_published(self, article_id: int) -> None:
        return None


async def test_successful_hide_forgets_online_snapshot() -> None:
    cached = sample_article(content="published body")
    cache = RecordingCache(existing=cached)
    hidden = sample_article(status=ArticleStatus.HIDDEN)
    repository = make_repository(HidingDao(hidden), cache)

    article = await repository.hide(3, 7)

    assert article == hidden
    assert cache.deleted_article_ids == [3]
    assert cache.stored_article is None
    assert cache.set_calls == []


async def test_hide_does_not_forget_cache_when_making_copy_is_missing() -> None:
    cached = sample_article(content="published body")
    cache = RecordingCache(existing=cached)
    repository = make_repository(HidingDao(None), cache)

    article = await repository.hide(3, 8)

    assert article is None
    assert cache.deleted_article_ids == []
    assert cache.stored_article == cached


async def test_failed_hide_does_not_forget_cache() -> None:
    cached = sample_article(content="published body")
    cache = RecordingCache(existing=cached)
    repository = make_repository(FailingHideDao(), cache)

    with pytest.raises(RuntimeError, match="commit failed"):
        await repository.hide(3, 7)

    assert cache.deleted_article_ids == []
    assert cache.stored_article == cached


async def test_successful_hide_stops_readers_from_hitting_stale_snapshot() -> None:
    cached = sample_article(content="published body")
    cache = RecordingCache(existing=cached)
    making = make_repository(HidingDao(sample_article(status=ArticleStatus.HIDDEN)), cache)
    online = OnlineArticleRepository(
        cast(OnlineArticleDao, HiddenOnlineDao()),
        cast(OnlineArticleCache, cache),
    )

    await making.hide(3, 7)
    article = await online.get_by_id(3)

    assert article is None
