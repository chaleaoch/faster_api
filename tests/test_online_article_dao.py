from datetime import datetime
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.online_article import OnlineArticle
from app.models.user import User
from app.repositories.dao.online_article import OnlineArticleDao
from app.schemas.article import ArticleStatus


class FakeAuthor:
    username = "alice"


class FakeSession:
    def __init__(self) -> None:
        self.online: OnlineArticle | None = None

    async def get(self, model: type[object], ident: int) -> object | None:
        if model is User:
            return FakeAuthor()
        if model is OnlineArticle:
            if self.online is not None and self.online.id == ident:
                return self.online
            return None
        return None


def online_row(*, status: str = ArticleStatus.PUBLISHED.value) -> OnlineArticle:
    return OnlineArticle(
        id=3,
        title="Hello",
        content="World",
        author_id=7,
        status=status,
        created_at=datetime(2026, 9, 14, 3, 0),
        updated_at=datetime(2026, 9, 14, 5, 0),
    )


def make_dao(session: FakeSession) -> OnlineArticleDao:
    return OnlineArticleDao(cast(AsyncSession, session))


async def test_reader_can_load_a_published_online_copy_by_id() -> None:
    session = FakeSession()
    session.online = online_row()
    dao = make_dao(session)

    article = await dao.get_published(3)

    assert article is not None
    assert article.id == 3
    assert article.title == "Hello"
    assert article.content == "World"
    assert article.status is ArticleStatus.PUBLISHED
    assert article.author_id == 7
    assert article.author_username == "alice"


async def test_hidden_or_missing_online_copy_is_not_found() -> None:
    missing_session = FakeSession()
    hidden_session = FakeSession()
    hidden_session.online = online_row(status=ArticleStatus.HIDDEN.value)

    assert await make_dao(missing_session).get_published(3) is None
    assert await make_dao(hidden_session).get_published(3) is None
