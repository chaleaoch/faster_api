from datetime import UTC, datetime

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.exceptions import UserConflictError, UserNotFoundError
from app.main import create_app
from app.schemas.user import UserCreate, UserResponse, UserUpdate
from tests.overrides import UserServiceOverride


class CreatingUserService:
    async def create_user(self, user_data: UserCreate) -> UserResponse:
        return UserResponse(
            id=1,
            username=user_data.username,
            email=str(user_data.email),
            is_active=user_data.is_active,
            created_at=datetime(2026, 8, 24, 8, 0, tzinfo=UTC),
        )


class ConflictingUserService:
    async def create_user(self, user_data: UserCreate) -> UserResponse:
        raise UserConflictError("username")


class ReadingUserService:
    async def get_user(self, user_id: int) -> UserResponse:
        return UserResponse(
            id=user_id,
            username="alice",
            email="alice@example.com",
            is_active=True,
            created_at=datetime(2026, 8, 24, 8, 0, tzinfo=UTC),
        )


class MissingUserService:
    async def get_user(self, user_id: int) -> UserResponse:
        raise UserNotFoundError(user_id)


class ListingUserService:
    async def list_users(
        self,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[UserResponse], int]:
        return (
            [
                UserResponse(
                    id=6,
                    username="alice",
                    email="alice@example.com",
                    is_active=True,
                    created_at=datetime(2026, 8, 24, 8, 0, tzinfo=UTC),
                ),
            ],
            21,
        )


class UpdatingUserService:
    async def update_user(self, user_id: int, user_data: UserUpdate) -> UserResponse:
        return UserResponse(
            id=user_id,
            username="alice",
            email=str(user_data.email or "alice@example.com"),
            is_active=user_data.is_active if user_data.is_active is not None else True,
            created_at=datetime(2026, 8, 24, 8, 0, tzinfo=UTC),
        )


class MissingUpdateUserService:
    async def update_user(self, user_id: int, user_data: UserUpdate) -> UserResponse:
        raise UserNotFoundError(user_id)


class ConflictingUpdateUserService:
    async def update_user(self, user_id: int, user_data: UserUpdate) -> UserResponse:
        raise UserConflictError("email")


class DeletingUserService:
    async def delete_user(self, user_id: int) -> None:
        return None


class MissingDeleteUserService:
    async def delete_user(self, user_id: int) -> None:
        raise UserNotFoundError(user_id)


def _app_with_user_service(service: object) -> FastAPI:
    return create_app(
        Settings(_env_file=None, create_tables_on_startup=False),
        extra_providers=[UserServiceOverride(service)],
    )


async def test_api_caller_can_create_a_normalized_user_account() -> None:
    app = _app_with_user_service(CreatingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/users",
            json={
                "username": "  Alice  ",
                "email": "  Alice@Example.COM  ",
                "password": "s3cret-pass",
            },
        )

    assert response.status_code == 201
    body = response.json()
    assert body == {
        "id": 1,
        "username": "alice",
        "email": "alice@example.com",
        "is_active": True,
        "created_at": "2026-08-24T08:00:00Z",
    }
    assert "password" not in body
    assert "password_hash" not in body


async def test_api_caller_sees_a_conflict_for_a_duplicate_user_account() -> None:
    app = _app_with_user_service(ConflictingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/users",
            json={
                "username": "alice",
                "email": "alice@example.com",
                "password": "s3cret-pass",
            },
        )

    assert response.status_code == 409
    assert response.json() == {"detail": "user account username already exists"}


async def test_api_caller_sees_validation_errors_for_invalid_account_fields() -> None:
    app = _app_with_user_service(CreatingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/users",
            json={"username": "   ", "email": "not-an-email"},
        )

    assert response.status_code == 422


async def test_api_caller_must_set_a_password_when_creating_an_account() -> None:
    app = _app_with_user_service(CreatingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/users",
            json={"username": "alice", "email": "alice@example.com"},
        )

    assert response.status_code == 422


async def test_api_caller_must_use_a_password_between_8_and_72_characters() -> None:
    app = _app_with_user_service(CreatingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        too_short = await client.post(
            "/api/v1/users",
            json={
                "username": "alice",
                "email": "alice@example.com",
                "password": "1234567",
            },
        )
        too_long = await client.post(
            "/api/v1/users",
            json={
                "username": "alice",
                "email": "alice@example.com",
                "password": "x" * 73,
            },
        )
        oversized_utf8 = await client.post(
            "/api/v1/users",
            json={
                "username": "alice",
                "email": "alice@example.com",
                "password": "你" * 37,
            },
        )

    assert too_short.status_code == 422
    assert too_long.status_code == 422
    assert oversized_utf8.status_code == 422


async def test_api_caller_can_get_a_user_account_by_id() -> None:
    app = _app_with_user_service(ReadingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/users/7")

    assert response.status_code == 200
    assert response.json()["id"] == 7
    assert response.json()["username"] == "alice"


async def test_api_caller_sees_not_found_for_a_missing_user_account() -> None:
    app = _app_with_user_service(MissingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/users/404")

    assert response.status_code == 404
    assert response.json() == {"detail": "user account 404 not found"}


async def test_api_caller_can_page_through_user_accounts() -> None:
    app = _app_with_user_service(ListingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/users?offset=5&limit=10")

    assert response.status_code == 200
    assert response.json()["total"] == 21
    assert response.json()["offset"] == 5
    assert response.json()["limit"] == 10
    assert response.json()["items"][0]["id"] == 6


async def test_user_account_list_uses_defaults_and_rejects_an_excessive_limit() -> None:
    app = _app_with_user_service(ListingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        default_response = await client.get("/api/v1/users")
        invalid_response = await client.get("/api/v1/users?limit=101")

    assert default_response.status_code == 200
    assert default_response.json()["offset"] == 0
    assert default_response.json()["limit"] == 20
    assert invalid_response.status_code == 422


async def test_api_caller_can_partially_update_a_user_account() -> None:
    app = _app_with_user_service(UpdatingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.patch(
            "/api/v1/users/7",
            json={"email": "  NEW@Example.COM  ", "is_active": False},
        )

    assert response.status_code == 200
    assert response.json()["id"] == 7
    assert response.json()["email"] == "new@example.com"
    assert response.json()["is_active"] is False


async def test_api_caller_sees_not_found_when_updating_a_missing_account() -> None:
    app = _app_with_user_service(MissingUpdateUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.patch("/api/v1/users/404", json={"is_active": False})

    assert response.status_code == 404


async def test_api_caller_sees_conflict_when_updating_to_a_duplicate_email() -> None:
    app = _app_with_user_service(ConflictingUpdateUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.patch(
            "/api/v1/users/7",
            json={"email": "taken@example.com"},
        )

    assert response.status_code == 409
    assert response.json() == {"detail": "user account email already exists"}


async def test_api_caller_cannot_set_account_fields_to_null() -> None:
    app = _app_with_user_service(UpdatingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.patch("/api/v1/users/7", json={"email": None})

    assert response.status_code == 422


async def test_api_caller_can_delete_a_user_account() -> None:
    app = _app_with_user_service(DeletingUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.delete("/api/v1/users/7")

    assert response.status_code == 204
    assert response.content == b""


async def test_api_caller_sees_not_found_when_deleting_a_missing_account() -> None:
    app = _app_with_user_service(MissingDeleteUserService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.delete("/api/v1/users/404")

    assert response.status_code == 404
