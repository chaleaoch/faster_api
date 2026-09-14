from datetime import datetime
from typing import cast

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.making_article import MakingArticle
from app.models.user import User
from app.repositories.dao.making_article import MakingArticleDao
from app.schemas.article import ArticleCreate, ArticleStatus, ArticleUpdate


class FakeAuthor:
    username = "alice"


class FakeSession:
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False
        self.added: list[MakingArticle] = []
        self.stored: MakingArticle | None = None

    def add(self, article: MakingArticle) -> None:
        article.id = 1
        now = datetime(2026, 9, 14, 3, 0)
        article.created_at = now
        article.updated_at = now
        self.added.append(article)
        self.stored = article

    async def flush(self) -> None:
        return None

    async def refresh(self, article: MakingArticle) -> None:
        return None

    async def get(self, model: type[object], ident: int) -> object | None:
        if model is User:
            return FakeAuthor()
        if model is MakingArticle:
            return self.stored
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
