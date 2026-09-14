from datetime import UTC, datetime
from typing import cast

import pytest

from app.repositories.cache.user import UserCache
from app.repositories.dao.user import UserDao
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate, UserDO, UserUpdate


def sample_user(**overrides: object) -> UserDO:
    payload: dict[str, object] = {
        "id": 8,
        "username": "database-alice",
        "email": "database@example.com",
        "is_active": True,
        "created_at": datetime(2026, 8, 24, 8, 0, tzinfo=UTC),
    }
    payload.update(overrides)
    return UserDO.model_validate(payload)


class CacheHit:
    async def get(self, user_id: int) -> UserDO | None:
        return sample_user(
            id=user_id,
            username="cached-alice",
            email="cached@example.com",
        )

    async def set(self, user: UserDO) -> None:
        raise AssertionError("cache hit must not write through to cache")

    async def delete(self, user_id: int) -> None:
        return None


class DaoMustNotBeRead:
    async def get_by_id(self, user_id: int) -> UserDO | None:
        raise AssertionError("cache hit must not require a database result")


class CacheMiss:
    def __init__(self) -> None:
        self.stored_user: UserDO | None = None
        self.deleted_user_ids: list[int] = []

    async def get(self, user_id: int) -> None:
        return None

    async def set(self, user: UserDO) -> None:
        self.stored_user = user

    async def delete(self, user_id: int) -> None:
        self.deleted_user_ids.append(user_id)


class DaoWithUser:
    def __init__(self, user: UserDO | None = None) -> None:
        self.user = user or sample_user()

    async def get_by_id(self, user_id: int) -> UserDO | None:
        return self.user

    async def get_by_username(self, username: str) -> None:
        return None

    async def get_by_email(self, email: str) -> None:
        return None

    async def add(self, user_data: UserCreate, password_hash: str) -> UserDO:
        return sample_user(
            id=9,
            username=user_data.username,
            email=str(user_data.email),
            is_active=user_data.is_active,
        )

    async def save(self, user_id: int, user_data: UserUpdate) -> UserDO | None:
        payload = self.user.model_dump()
        if "username" in user_data.model_fields_set:
            payload["username"] = user_data.username
        if "email" in user_data.model_fields_set:
            payload["email"] = str(user_data.email)
        if "is_active" in user_data.model_fields_set:
            payload["is_active"] = user_data.is_active
        self.user = UserDO.model_validate(payload)
        return self.user

    async def delete(self, user_id: int) -> None:
        return None

    async def list(self, *, offset: int, limit: int) -> tuple[list[UserDO], int]:
        return [self.user], 1


class MissingUserDao:
    async def get_by_id(self, user_id: int) -> None:
        return None

    async def save(self, user_id: int, user_data: UserUpdate) -> None:
        return None


class FailingWriteDao:
    async def add(self, user_data: UserCreate, password_hash: str) -> UserDO:
        raise RuntimeError("commit failed")

    async def save(self, user_id: int, user_data: UserUpdate) -> UserDO:
        raise RuntimeError("commit failed")

    async def delete(self, user_id: int) -> None:
        raise RuntimeError("commit failed")


def make_repository(dao: object, cache: object) -> UserRepository:
    return UserRepository(cast(UserDao, dao), cast(UserCache, cache))


async def test_user_account_detail_can_be_returned_from_cache() -> None:
    repository = make_repository(DaoMustNotBeRead(), CacheHit())

    user = await repository.get_by_id(7)

    assert user is not None
    assert user.id == 7
    assert user.username == "cached-alice"


async def test_user_account_cache_miss_reads_and_caches_database_result() -> None:
    cache = CacheMiss()
    repository = make_repository(DaoWithUser(), cache)

    user = await repository.get_by_id(8)

    assert user == sample_user()
    assert cache.stored_user == sample_user()


async def test_missing_user_account_is_not_negative_cached() -> None:
    cache = CacheMiss()
    repository = make_repository(MissingUserDao(), cache)

    user = await repository.get_by_id(404)

    assert user is None
    assert cache.stored_user is None


async def test_load_by_id_does_not_use_cache() -> None:
    repository = make_repository(DaoWithUser(), CacheHit())

    user = await repository.load_by_id(8)

    assert user == sample_user()
    assert user.username == "database-alice"


async def test_remember_stores_account_snapshot_in_cache() -> None:
    cache = CacheMiss()
    repository = make_repository(MissingUserDao(), cache)
    user = sample_user(id=3, username="bob")

    await repository.remember(user)

    assert cache.stored_user == user


async def test_forget_removes_account_snapshot_from_cache() -> None:
    cache = CacheMiss()
    repository = make_repository(MissingUserDao(), cache)

    await repository.forget(8)

    assert cache.deleted_user_ids == [8]


async def test_list_users_does_not_touch_cache() -> None:
    cache = CacheMiss()
    repository = make_repository(DaoWithUser(), cache)

    users, total = await repository.list(offset=0, limit=20)

    assert total == 1
    assert users[0].username == "database-alice"
    assert cache.stored_user is None


async def test_add_remembers_account_snapshot_after_dao_succeeds() -> None:
    cache = CacheMiss()
    repository = make_repository(DaoWithUser(), cache)

    user = await repository.add(
        UserCreate(username="bob", email="bob@example.com", password="s3cret-pass"),
        "hashed",
    )

    assert user.username == "bob"
    assert cache.stored_user == user


async def test_add_does_not_remember_when_dao_fails() -> None:
    cache = CacheMiss()
    repository = make_repository(FailingWriteDao(), cache)

    with pytest.raises(RuntimeError, match="commit failed"):
        await repository.add(
            UserCreate(username="bob", email="bob@example.com", password="s3cret-pass"),
            "hashed",
        )

    assert cache.stored_user is None


async def test_save_remembers_account_snapshot_after_dao_succeeds() -> None:
    cache = CacheMiss()
    repository = make_repository(DaoWithUser(), cache)

    user = await repository.save(8, UserUpdate(email="new@example.com"))

    assert user is not None
    assert user.email == "new@example.com"
    assert cache.stored_user == user


async def test_save_does_not_remember_when_account_is_missing() -> None:
    cache = CacheMiss()
    repository = make_repository(MissingUserDao(), cache)

    user = await repository.save(404, UserUpdate(email="new@example.com"))

    assert user is None
    assert cache.stored_user is None


async def test_save_does_not_remember_when_dao_fails() -> None:
    cache = CacheMiss()
    repository = make_repository(FailingWriteDao(), cache)

    with pytest.raises(RuntimeError, match="commit failed"):
        await repository.save(8, UserUpdate(email="new@example.com"))

    assert cache.stored_user is None


async def test_delete_forgets_account_snapshot_after_dao_succeeds() -> None:
    cache = CacheMiss()
    repository = make_repository(DaoWithUser(), cache)

    await repository.delete(8)

    assert cache.deleted_user_ids == [8]


async def test_delete_does_not_forget_when_dao_fails() -> None:
    cache = CacheMiss()
    repository = make_repository(FailingWriteDao(), cache)

    with pytest.raises(RuntimeError, match="commit failed"):
        await repository.delete(8)

    assert cache.deleted_user_ids == []
