from datetime import datetime
from typing import cast

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.making_article import MakingArticle
from app.models.online_article import OnlineArticle
from app.models.user import User
from app.repositories.dao.making_article import MakingArticleDao
from app.schemas.article import ArticleCreate, ArticleStatus, ArticleUpdate


class FakeAuthor:
    username = "alice"


class FakeSession:
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False
        self.added: list[object] = []
        self.stored: MakingArticle | None = None
        self.online: OnlineArticle | None = None

    def add(self, entity: object) -> None:
        now = datetime(2026, 9, 14, 3, 0)
        if isinstance(entity, MakingArticle):
            entity.id = 1
            entity.created_at = now
            entity.updated_at = now
            self.stored = entity
        elif isinstance(entity, OnlineArticle):
            if entity.created_at is None:
                entity.created_at = now
            if entity.updated_at is None:
                entity.updated_at = now
            self.online = entity
        self.added.append(entity)

    async def flush(self) -> None:
        return None

    async def refresh(self, entity: object) -> None:
        return None

    async def get(self, model: type[object], ident: int) -> object | None:
        if model is User:
            return FakeAuthor()
        if model is MakingArticle:
            if self.stored is not None and self.stored.id == ident:
                return self.stored
            return None
        if model is OnlineArticle:
            if self.online is not None and self.online.id == ident:
                return self.online
            return None
        return None

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True


class FailingCommitSession(FakeSession):
    async def commit(self) -> None:
        raise RuntimeError("commit failed")


def make_dao(session: FakeSession) -> MakingArticleDao:
    return MakingArticleDao(cast(AsyncSession, session))


async def test_creating_a_making_copy_commits_in_the_dao() -> None:
    session = FakeSession()
    dao = make_dao(session)

    article = await dao.add(
        7,
        ArticleCreate(title="Hello", content="World"),
    )

    assert article.status is ArticleStatus.UNPUBLISHED
    assert article.author_id == 7
    assert article.author_username == "alice"
    assert session.committed is True
    assert session.rolled_back is False


async def test_saving_a_making_copy_commits_and_marks_it_unpublished() -> None:
    session = FakeSession()
    session.stored = MakingArticle(
        id=3,
        title="Hello",
        content="World",
        author_id=7,
        status=ArticleStatus.PUBLISHED.value,
        created_at=datetime(2026, 9, 14, 3, 0),
        updated_at=datetime(2026, 9, 14, 3, 0),
    )
    dao = make_dao(session)

    article = await dao.save(3, 7, ArticleUpdate(title="Next", content="Draft"))

    assert article is not None
    assert article.title == "Next"
    assert article.content == "Draft"
    assert article.status is ArticleStatus.UNPUBLISHED
    assert session.committed is True
    assert session.rolled_back is False


async def test_saving_someone_elses_making_copy_does_not_commit() -> None:
    session = FakeSession()
    session.stored = MakingArticle(
        id=3,
        title="Hello",
        content="World",
        author_id=7,
        status=ArticleStatus.UNPUBLISHED.value,
        created_at=datetime(2026, 9, 14, 3, 0),
        updated_at=datetime(2026, 9, 14, 3, 0),
    )
    dao = make_dao(session)

    article = await dao.save(3, 8, ArticleUpdate(title="Nope"))

    assert article is None
    assert session.committed is False
    assert session.stored.title == "Hello"


async def test_failed_making_copy_commit_rolls_back() -> None:
    session = FailingCommitSession()
    dao = make_dao(session)

    with pytest.raises(RuntimeError, match="commit failed"):
        await dao.add(7, ArticleCreate(title="Hello", content="World"))

    assert session.rolled_back is True


def stored_making_copy(*, status: str = ArticleStatus.UNPUBLISHED.value) -> MakingArticle:
    return MakingArticle(
        id=3,
        title="Hello",
        content="World",
        author_id=7,
        status=status,
        created_at=datetime(2026, 9, 14, 3, 0),
        updated_at=datetime(2026, 9, 14, 3, 0),
    )


def stored_online_copy(*, status: str, updated_at: datetime) -> OnlineArticle:
    return OnlineArticle(
        id=3,
        title="Hello",
        content="World",
        author_id=7,
        status=status,
        created_at=datetime(2026, 9, 14, 3, 0),
        updated_at=updated_at,
    )


async def test_publishing_a_making_copy_commits_both_tables_as_published() -> None:
    session = FakeSession()
    session.stored = stored_making_copy()
    dao = make_dao(session)

    article = await dao.publish(3, 7)

    assert article is not None
    assert article.id == 3
    assert article.status is ArticleStatus.PUBLISHED
    assert session.stored is not None
    assert session.stored.status == ArticleStatus.PUBLISHED.value
    assert session.online is not None
    assert session.online.id == 3
    assert session.online.title == "Hello"
    assert session.online.content == "World"
    assert session.online.author_id == 7
    assert session.online.status == ArticleStatus.PUBLISHED.value
    assert session.committed is True
    assert session.rolled_back is False


async def test_publishing_upserts_an_existing_published_copy() -> None:
    session = FakeSession()
    session.stored = stored_making_copy(status=ArticleStatus.UNPUBLISHED.value)
    session.stored.title = "Next"
    session.stored.content = "Edited"
    session.online = stored_online_copy(
        status=ArticleStatus.PUBLISHED.value,
        updated_at=datetime(2026, 9, 14, 5, 0),
    )
    dao = make_dao(session)

    article = await dao.publish(3, 7)

    assert article is not None
    assert article.title == "Next"
    assert article.content == "Edited"
    assert session.online.title == "Next"
    assert session.online.content == "Edited"
    assert session.online.status == ArticleStatus.PUBLISHED.value
    assert session.committed is True
    assert len([entity for entity in session.added if isinstance(entity, OnlineArticle)]) == 0


async def test_publishing_someone_elses_making_copy_does_not_commit() -> None:
    session = FakeSession()
    session.stored = stored_making_copy()
    dao = make_dao(session)

    article = await dao.publish(3, 8)

    assert article is None
    assert session.committed is False
    assert session.online is None
    assert session.stored.status == ArticleStatus.UNPUBLISHED.value


async def test_failed_publish_commit_rolls_back() -> None:
    session = FailingCommitSession()
    session.stored = stored_making_copy()
    dao = make_dao(session)

    with pytest.raises(RuntimeError, match="commit failed"):
        await dao.publish(3, 7)

    assert session.rolled_back is True


async def test_saving_a_making_copy_does_not_change_published_content() -> None:
    session = FakeSession()
    session.stored = stored_making_copy(status=ArticleStatus.PUBLISHED.value)
    session.online = stored_online_copy(
        status=ArticleStatus.PUBLISHED.value,
        updated_at=datetime(2026, 9, 14, 5, 0),
    )
    dao = make_dao(session)

    article = await dao.save(3, 7, ArticleUpdate(title="Next", content="Edited"))

    assert article is not None
    assert article.title == "Next"
    assert article.content == "Edited"
    assert article.status is ArticleStatus.UNPUBLISHED
    assert session.online.title == "Hello"
    assert session.online.content == "World"
    assert session.online.status == ArticleStatus.PUBLISHED.value


async def test_hiding_an_unpublished_making_copy_does_not_insert_an_online_row() -> None:
    session = FakeSession()
    session.stored = stored_making_copy()
    dao = make_dao(session)

    article = await dao.hide(3, 7)

    assert article is not None
    assert article.status is ArticleStatus.HIDDEN
    assert session.stored is not None
    assert session.stored.status == ArticleStatus.HIDDEN.value
    assert session.online is None
    assert session.committed is True
    assert session.rolled_back is False


async def test_hiding_a_published_article_marks_both_tables_hidden() -> None:
    session = FakeSession()
    session.stored = stored_making_copy(status=ArticleStatus.PUBLISHED.value)
    session.online = stored_online_copy(
        status=ArticleStatus.PUBLISHED.value,
        updated_at=datetime(2026, 9, 14, 5, 0),
    )
    dao = make_dao(session)

    article = await dao.hide(3, 7)

    assert article is not None
    assert article.status is ArticleStatus.HIDDEN
    assert session.stored is not None
    assert session.stored.status == ArticleStatus.HIDDEN.value
    assert session.online.status == ArticleStatus.HIDDEN.value
    assert session.online.title == "Hello"
    assert session.online.content == "World"
    assert session.committed is True
    assert session.rolled_back is False


async def test_hiding_someone_elses_making_copy_does_not_commit() -> None:
    session = FakeSession()
    session.stored = stored_making_copy(status=ArticleStatus.PUBLISHED.value)
    session.online = stored_online_copy(
        status=ArticleStatus.PUBLISHED.value,
        updated_at=datetime(2026, 9, 14, 5, 0),
    )
    dao = make_dao(session)

    article = await dao.hide(3, 8)

    assert article is None
    assert session.committed is False
    assert session.stored.status == ArticleStatus.PUBLISHED.value
    assert session.online.status == ArticleStatus.PUBLISHED.value


async def test_failed_hide_commit_rolls_back() -> None:
    session = FailingCommitSession()
    session.stored = stored_making_copy(status=ArticleStatus.PUBLISHED.value)
    dao = make_dao(session)

    with pytest.raises(RuntimeError, match="commit failed"):
        await dao.hide(3, 7)

    assert session.rolled_back is True


async def test_publishing_a_hidden_article_restores_both_tables() -> None:
    session = FakeSession()
    session.stored = stored_making_copy(status=ArticleStatus.HIDDEN.value)
    session.stored.title = "Next"
    session.stored.content = "Edited"
    session.online = stored_online_copy(
        status=ArticleStatus.HIDDEN.value,
        updated_at=datetime(2026, 9, 14, 6, 0),
    )
    dao = make_dao(session)

    article = await dao.publish(3, 7)

    assert article is not None
    assert article.status is ArticleStatus.PUBLISHED
    assert article.title == "Next"
    assert article.content == "Edited"
    assert session.stored.status == ArticleStatus.PUBLISHED.value
    assert session.online.status == ArticleStatus.PUBLISHED.value
    assert session.online.title == "Next"
    assert session.online.content == "Edited"
    assert session.committed is True


async def test_saving_a_hidden_making_copy_keeps_the_online_copy_hidden() -> None:
    session = FakeSession()
    session.stored = stored_making_copy(status=ArticleStatus.HIDDEN.value)
    session.online = stored_online_copy(
        status=ArticleStatus.HIDDEN.value,
        updated_at=datetime(2026, 9, 14, 6, 0),
    )
    dao = make_dao(session)

    article = await dao.save(3, 7, ArticleUpdate(title="Next", content="Edited"))

    assert article is not None
    assert article.title == "Next"
    assert article.content == "Edited"
    assert article.status is ArticleStatus.UNPUBLISHED
    assert session.online.title == "Hello"
    assert session.online.content == "World"
    assert session.online.status == ArticleStatus.HIDDEN.value
