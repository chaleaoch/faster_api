from datetime import UTC, datetime
from typing import cast

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import UserConflictError, UserNotFoundError
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate, UserDO, UserUpdate
from app.services.user import UserService


def sample_user(**overrides: object) -> UserDO:
    payload: dict[str, object] = {
        "id": 7,
        "username": "alice",
        "email": "alice@example.com",
        "is_active": True,
        "created_at": datetime(2026, 8, 24, 8, 0, tzinfo=UTC),
    }
    payload.update(overrides)
    return UserDO.model_validate(payload)


class FakeUserRepository:
    def __init__(
        self,
        *,
        existing_username: UserDO | None = None,
        existing_email: UserDO | None = None,
        user_by_id: UserDO | None = None,
        add_error: Exception | None = None,
        save_error: Exception | None = None,
        delete_error: Exception | None = None,
    ) -> None:
        self.existing_username = existing_username
        self.existing_email = existing_email
        self.user_by_id = user_by_id
        self.add_error = add_error
        self.save_error = save_error
        self.delete_error = delete_error
        self.remembered: UserDO | None = None
        self.forgotten_ids: list[int] = []
        self.stored_password_hash: str | None = None

    async def get_by_id(self, user_id: int) -> UserDO | None:
        return self.user_by_id

    async def load_by_id(self, user_id: int) -> UserDO | None:
        return self.user_by_id

    async def get_by_username(self, username: str) -> UserDO | None:
        return self.existing_username

    async def get_by_email(self, email: str) -> UserDO | None:
        return self.existing_email

    async def add(self, user_data: UserCreate, password_hash: str) -> UserDO:
        self.stored_password_hash = password_hash
        if self.add_error is not None:
            raise self.add_error
        return sample_user(
            id=1,
            username=user_data.username,
            email=str(user_data.email),
            is_active=user_data.is_active,
        )

    async def save(self, user_id: int, user_data: UserUpdate) -> UserDO | None:
        if self.save_error is not None:
            raise self.save_error
        if self.user_by_id is None:
            return None
        payload = self.user_by_id.model_dump()
        if "username" in user_data.model_fields_set:
            payload["username"] = user_data.username
        if "email" in user_data.model_fields_set:
            payload["email"] = str(user_data.email)
        if "is_active" in user_data.model_fields_set:
            payload["is_active"] = user_data.is_active
        updated = UserDO.model_validate(payload)
        self.user_by_id = updated
        return updated

    async def delete(self, user_id: int) -> None:
        if self.delete_error is not None:
            raise self.delete_error

    async def remember(self, user: UserDO) -> None:
        self.remembered = user

    async def forget(self, user_id: int) -> None:
        self.forgotten_ids.append(user_id)


class FakeSession:
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True


class FailingCommitSession(FakeSession):
    async def commit(self) -> None:
        raise RuntimeError("commit failed")


def make_service(
    repository: FakeUserRepository,
    session: FakeSession,
) -> UserService:
    return UserService(
        cast(UserRepository, repository),
        cast(AsyncSession, session),
    )


async def test_create_user_account_commits_the_transaction() -> None:
    repository = FakeUserRepository()
    session = FakeSession()
    service = make_service(repository, session)

    user = await service.create_user(
        UserCreate(username="alice", email="alice@example.com", password="s3cret-pass"),
    )

    assert user.username == "alice"
    assert session.committed is True
    assert session.rolled_back is False
    assert repository.remembered == user
    assert repository.stored_password_hash is not None
    assert repository.stored_password_hash != "s3cret-pass"


async def test_duplicate_user_account_rolls_back_without_committing() -> None:
    repository = FakeUserRepository(existing_username=sample_user())
    session = FakeSession()
    service = make_service(repository, session)

    with pytest.raises(UserConflictError, match="username"):
        await service.create_user(
            UserCreate(
                username="alice",
                email="second@example.com",
                password="s3cret-pass",
            ),
        )

    assert session.committed is False
    assert session.rolled_back is True
    assert repository.remembered is None


async def test_database_uniqueness_conflict_rolls_back_the_transaction() -> None:
    repository = FakeUserRepository(
        add_error=IntegrityError("INSERT", {}, Exception("duplicate")),
    )
    session = FakeSession()
    service = make_service(repository, session)

    with pytest.raises(UserConflictError, match="already exists"):
        await service.create_user(
            UserCreate(username="alice", email="alice@example.com", password="s3cret-pass"),
        )

    assert session.committed is False
    assert session.rolled_back is True
    assert repository.remembered is None


async def test_failed_database_commit_does_not_remember_the_account() -> None:
    repository = FakeUserRepository()
    session = FailingCommitSession()
    service = make_service(repository, session)

    with pytest.raises(RuntimeError, match="commit failed"):
        await service.create_user(
            UserCreate(username="bob", email="bob@example.com", password="s3cret-pass"),
        )

    assert session.rolled_back is True
    assert repository.remembered is None


async def test_update_user_account_commits_the_transaction() -> None:
    repository = FakeUserRepository(user_by_id=sample_user())
    session = FakeSession()
    service = make_service(repository, session)

    user = await service.update_user(
        7,
        UserUpdate(email="new@example.com", is_active=False),
    )

    assert user.email == "new@example.com"
    assert user.is_active is False
    assert session.committed is True
    assert session.rolled_back is False
    assert repository.remembered == user


async def test_update_database_conflict_rolls_back_the_transaction() -> None:
    repository = FakeUserRepository(
        user_by_id=sample_user(),
        save_error=IntegrityError("UPDATE", {}, Exception("duplicate")),
    )
    session = FakeSession()
    service = make_service(repository, session)

    with pytest.raises(UserConflictError, match="already exists"):
        await service.update_user(7, UserUpdate(email="new@example.com"))

    assert session.committed is False
    assert session.rolled_back is True
    assert repository.remembered is None


async def test_delete_user_account_commits_the_transaction() -> None:
    repository = FakeUserRepository(user_by_id=sample_user())
    session = FakeSession()
    service = make_service(repository, session)

    await service.delete_user(7)

    assert session.committed is True
    assert session.rolled_back is False
    assert repository.forgotten_ids == [7]


async def test_delete_failure_rolls_back_the_transaction() -> None:
    repository = FakeUserRepository(
        user_by_id=sample_user(),
        delete_error=RuntimeError("delete failed"),
    )
    session = FakeSession()
    service = make_service(repository, session)

    with pytest.raises(RuntimeError, match="delete failed"):
        await service.delete_user(7)

    assert session.committed is False
    assert session.rolled_back is True
    assert repository.forgotten_ids == []


async def test_delete_missing_user_account_rolls_back_without_forgetting() -> None:
    repository = FakeUserRepository()
    session = FakeSession()
    service = make_service(repository, session)

    with pytest.raises(UserNotFoundError):
        await service.delete_user(404)

    assert session.committed is False
    assert session.rolled_back is True
    assert repository.forgotten_ids == []
