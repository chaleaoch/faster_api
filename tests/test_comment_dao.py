from datetime import datetime
from typing import cast

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comment import Comment
from app.models.online_article import OnlineArticle
from app.models.user import User
from app.repositories.dao.comment import CommentDao
from app.schemas.article import ArticleStatus
from app.schemas.comment import CommentCreate


class _ScalarResult:
    def __init__(self, items: list[Comment]) -> None:
        self._items = items

    def all(self) -> list[Comment]:
        return self._items


class _CountResult:
    def __init__(self, total: int) -> None:
        self._total = total

    def scalar_one(self) -> int:
        return self._total


class FakeCommenter:
    username = "bob"


class FakeSession:
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False
        self.added: list[object] = []
        self.online: OnlineArticle | None = None
        self.deleted: list[object] = []
        self.comments: list[Comment] = []

    def add(self, entity: object) -> None:
        if isinstance(entity, Comment):
            entity.id = 1
            entity.created_at = datetime(2026, 9, 14, 7, 0)
            self.comments.append(entity)
        self.added.append(entity)

    async def flush(self) -> None:
        return None

    async def refresh(self, entity: object) -> None:
        return None

    async def get(self, model: type[object], ident: int) -> object | None:
        if model is User:
            return FakeCommenter()
        if model is OnlineArticle:
            if self.online is not None and self.online.id == ident:
                return self.online
            return None
        if model is Comment:
            for comment in self.comments:
                if comment.id == ident:
                    return comment
            return None
        return None

    async def scalars(self, _statement: object) -> object:
        return _ScalarResult(list(self.comments))

    async def execute(self, _statement: object) -> object:
        return _CountResult(len(self.comments))

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True

    async def delete(self, entity: object) -> None:
        self.deleted.append(entity)
        if entity in self.comments:
            self.comments.remove(entity)


class FailingCommitSession(FakeSession):
    async def commit(self) -> None:
        raise RuntimeError("commit failed")


def published_online_copy() -> OnlineArticle:
    return OnlineArticle(
        id=3,
        title="Hello",
        content="World",
        author_id=7,
        status=ArticleStatus.PUBLISHED.value,
        created_at=datetime(2026, 9, 14, 3, 0),
        updated_at=datetime(2026, 9, 14, 5, 0),
    )


def make_dao(session: FakeSession) -> CommentDao:
    return CommentDao(cast(AsyncSession, session))


async def test_creating_a_comment_on_a_published_article_commits_in_the_dao() -> None:
    session = FakeSession()
    session.online = published_online_copy()
    dao = make_dao(session)

    comment = await dao.add(3, 8, CommentCreate(content="Nice piece"))

    assert comment is not None
    assert comment.article_id == 3
    assert comment.commenter_id == 8
    assert comment.commenter_username == "bob"
    assert comment.content == "Nice piece"
    assert session.committed is True
    assert session.rolled_back is False


async def test_creating_a_comment_when_the_article_is_not_published_does_not_commit() -> None:
    missing = FakeSession()
    hidden = FakeSession()
    hidden.online = published_online_copy()
    hidden.online.status = ArticleStatus.HIDDEN.value

    assert await make_dao(missing).add(3, 8, CommentCreate(content="Nice piece")) is None
    assert missing.committed is False
    assert await make_dao(hidden).add(3, 8, CommentCreate(content="Nice piece")) is None
    assert hidden.committed is False
    assert hidden.added == []


async def test_failed_comment_commit_rolls_back() -> None:
    session = FailingCommitSession()
    session.online = published_online_copy()
    dao = make_dao(session)

    with pytest.raises(RuntimeError, match="commit failed"):
        await dao.add(3, 8, CommentCreate(content="Nice piece"))

    assert session.rolled_back is True


def stored_comment(*, comment_id: int = 1, commenter_id: int = 8) -> Comment:
    return Comment(
        id=comment_id,
        article_id=3,
        commenter_id=commenter_id,
        content="Nice piece",
        created_at=datetime(2026, 9, 14, 7, 0),
    )


async def test_listing_comments_requires_a_published_online_copy() -> None:
    published = FakeSession()
    published.online = published_online_copy()
    published.comments = [stored_comment()]
    hidden = FakeSession()
    hidden.online = published_online_copy()
    hidden.online.status = ArticleStatus.HIDDEN.value
    hidden.comments = [stored_comment()]

    listed = await make_dao(published).list_for_published(3, offset=0, limit=20)
    assert listed is not None
    items, total = listed
    assert total == 1
    assert items[0].id == 1
    assert items[0].commenter_username == "bob"
    assert items[0].content == "Nice piece"
    assert await make_dao(hidden).list_for_published(3, offset=0, limit=20) is None
    assert await make_dao(FakeSession()).list_for_published(3, offset=0, limit=20) is None


async def test_comments_remain_listable_after_the_article_is_republished() -> None:
    session = FakeSession()
    session.online = published_online_copy()
    session.comments = [stored_comment()]
    dao = make_dao(session)

    session.online.status = ArticleStatus.HIDDEN.value
    assert await dao.list_for_published(3, offset=0, limit=20) is None
    assert session.comments[0].content == "Nice piece"

    session.online.status = ArticleStatus.PUBLISHED.value
    listed = await dao.list_for_published(3, offset=0, limit=20)
    assert listed is not None
    items, total = listed
    assert total == 1
    assert items[0].id == 1
    assert items[0].content == "Nice piece"


async def test_deleting_own_comment_commits_in_the_dao() -> None:
    session = FakeSession()
    session.comments = [stored_comment()]
    dao = make_dao(session)

    deleted = await dao.delete_for_commenter(3, 1, 8)

    assert deleted is True
    assert session.committed is True
    assert session.comments == []


async def test_deleting_someone_elses_comment_does_not_commit() -> None:
    session = FakeSession()
    session.comments = [stored_comment(commenter_id=8)]
    dao = make_dao(session)

    deleted = await dao.delete_for_commenter(3, 1, 7)

    assert deleted is False
    assert session.committed is False
    assert session.comments[0].id == 1


async def test_deleting_an_unknown_comment_does_not_commit() -> None:
    session = FakeSession()
    session.comments = [stored_comment()]
    dao = make_dao(session)

    missing = await dao.delete_for_commenter(3, 99, 8)
    other_article = await dao.delete_for_commenter(9, 1, 8)

    assert missing is False
    assert other_article is False
    assert session.committed is False
    assert session.comments[0].id == 1


async def test_failed_comment_delete_rolls_back() -> None:
    session = FailingCommitSession()
    session.comments = [stored_comment()]
    dao = make_dao(session)

    with pytest.raises(RuntimeError, match="commit failed"):
        await dao.delete_for_commenter(3, 1, 8)

    assert session.rolled_back is True
