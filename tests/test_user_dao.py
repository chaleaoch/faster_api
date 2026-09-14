from datetime import datetime
from typing import cast

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.redis.client import RedisClient
from app.models.user import User
from app.repositories.dao.user import UserDao
from app.schemas.user import UserCreate, UserUpdate


class FakeSession:
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False
        self.added: list[object] = []
        self.stored: User | None = None
        self.deleted: list[object] = []

    def add(self, entity: object) -> None:
        if isinstance(entity, User):
            entity.id = 1
            entity.created_at = datetime(2026, 8, 24, 8, 0)
            self.stored = entity
        self.added.append(entity)

    async def flush(self) -> None:
        return None

    async def refresh(self, entity: object) -> None:
        return None

    async def get(self, model: type[object], ident: int) -> object | None:
        if model is User and self.stored is not None and self.stored.id == ident:
            return self.stored
        return None

    async def commit(self) -> None:
        self.committed = True
        if self.deleted:
            self.stored = None

    async def rollback(self) -> None:
        self.rolled_back = True

    async def delete(self, entity: object) -> None:
        self.deleted.append(entity)


class FailingCommitSession(FakeSession):
    async def commit(self) -> None:
        raise RuntimeError("commit failed")


def stored_user(
    *,
    user_id: int = 7,
    username: str = "alice",
    email: str = "alice@example.com",
    is_active: bool = True,
) -> User:
    return User(
        id=user_id,
        username=username,
        email=email,
        password_hash="hashed",
        is_active=is_active,
        created_at=datetime(2026, 8, 24, 8, 0),
    )


def make_dao(session: FakeSession) -> UserDao:
    return UserDao(cast(AsyncSession, session), cast(RedisClient, object()))


async def test_creating_an_account_commits_in_the_dao() -> None:
    session = FakeSession()
    dao = make_dao(session)

    user = await dao.add(
        UserCreate(username="alice", email="alice@example.com", password="s3cret-pass"),
        "hashed",
    )

    assert user.id == 1
    assert user.username == "alice"
    assert user.email == "alice@example.com"
    assert session.committed is True
    assert session.rolled_back is False


async def test_failed_create_commit_rolls_back() -> None:
    session = FailingCommitSession()
    dao = make_dao(session)

    with pytest.raises(RuntimeError, match="commit failed"):
        await dao.add(
            UserCreate(username="bob", email="bob@example.com", password="s3cret-pass"),
            "hashed",
        )

    assert session.rolled_back is True


async def test_updating_an_account_commits_in_the_dao() -> None:
    session = FakeSession()
    session.stored = stored_user()
    dao = make_dao(session)

    user = await dao.save(7, UserUpdate(email="new@example.com", is_active=False))

    assert user is not None
    assert user.email == "new@example.com"
    assert user.is_active is False
    assert session.committed is True
    assert session.rolled_back is False


async def test_updating_a_missing_account_does_not_commit() -> None:
    session = FakeSession()
    dao = make_dao(session)

    user = await dao.save(404, UserUpdate(email="new@example.com"))

    assert user is None
    assert session.committed is False
    assert session.rolled_back is False


async def test_failed_update_commit_rolls_back() -> None:
    session = FailingCommitSession()
    session.stored = stored_user()
    dao = make_dao(session)

    with pytest.raises(RuntimeError, match="commit failed"):
        await dao.save(7, UserUpdate(email="new@example.com"))

    assert session.rolled_back is True


async def test_deleting_an_account_commits_in_the_dao() -> None:
    session = FakeSession()
    session.stored = stored_user()
    dao = make_dao(session)

    await dao.delete(7)

    assert session.stored is None
    assert session.committed is True
    assert session.rolled_back is False


async def test_deleting_a_missing_account_does_not_commit() -> None:
    session = FakeSession()
    dao = make_dao(session)

    await dao.delete(404)

    assert session.committed is False
    assert session.rolled_back is False
    assert session.deleted == []


async def test_failed_delete_commit_rolls_back() -> None:
    session = FailingCommitSession()
    session.stored = stored_user()
    dao = make_dao(session)

    with pytest.raises(RuntimeError, match="commit failed"):
        await dao.delete(7)

    assert session.rolled_back is True
    assert session.stored is not None
