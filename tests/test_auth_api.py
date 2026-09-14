from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.exceptions import InactiveAccountError, InvalidCredentialsError
from app.main import create_app
from app.schemas.auth import LoginRequest, RefreshRequest, TokenPair
from tests.overrides import AuthServiceOverride


class LoggingInAuthService:
    async def login(self, credentials: LoginRequest) -> TokenPair:
        return TokenPair(
            access_token="access-token",
            refresh_token="refresh-token",
            token_type="bearer",
        )


class RefreshingAuthService:
    async def refresh(self, request: RefreshRequest) -> TokenPair:
        return TokenPair(
            access_token="new-access-token",
            refresh_token="new-refresh-token",
            token_type="bearer",
        )


class LoggingOutAuthService:
    async def logout(self, request: RefreshRequest) -> None:
        return None


class RejectingAuthService:
    async def login(self, credentials: LoginRequest) -> TokenPair:
        raise InvalidCredentialsError

    async def refresh(self, request: RefreshRequest) -> TokenPair:
        raise InvalidCredentialsError


class InactiveAuthService:
    async def login(self, credentials: LoginRequest) -> TokenPair:
        raise InactiveAccountError


def _app_with_auth_service(service: object) -> FastAPI:
    return create_app(
        Settings(_env_file=None, create_tables_on_startup=False),
        extra_providers=[AuthServiceOverride(service)],
    )


async def test_api_caller_can_log_in_with_username_and_password() -> None:
    app = _app_with_auth_service(LoggingInAuthService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/auth/login",
            json={"username": "alice", "password": "s3cret-pass"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "access_token": "access-token",
        "refresh_token": "refresh-token",
        "token_type": "bearer",
    }


async def test_api_caller_can_refresh_tokens() -> None:
    app = _app_with_auth_service(RefreshingAuthService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "old-refresh-token"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "access_token": "new-access-token",
        "refresh_token": "new-refresh-token",
        "token_type": "bearer",
    }


async def test_api_caller_can_log_out_with_a_refresh_token() -> None:
    app = _app_with_auth_service(LoggingOutAuthService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": "refresh-token"},
        )

    assert response.status_code == 204
    assert response.content == b""


async def test_logging_out_an_already_revoked_refresh_token_is_still_no_content() -> None:
    app = _app_with_auth_service(LoggingOutAuthService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        first = await client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": "refresh-token"},
        )
        second = await client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": "refresh-token"},
        )

    assert first.status_code == 204
    assert second.status_code == 204


async def test_unknown_username_and_wrong_password_share_the_same_unauthorized_shape() -> None:
    app = _app_with_auth_service(RejectingAuthService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        unknown_username = await client.post(
            "/api/v1/auth/login",
            json={"username": "missing", "password": "s3cret-pass"},
        )
        wrong_password = await client.post(
            "/api/v1/auth/login",
            json={"username": "alice", "password": "wrong-pass"},
        )
        bad_refresh = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "already-revoked"},
        )

    assert unknown_username.status_code == 401
    assert wrong_password.status_code == 401
    assert bad_refresh.status_code == 401
    assert unknown_username.json() == wrong_password.json() == bad_refresh.json()
    assert unknown_username.json() == {"detail": "invalid credentials"}


async def test_inactive_account_cannot_log_in() -> None:
    app = _app_with_auth_service(InactiveAuthService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/auth/login",
            json={"username": "alice", "password": "s3cret-pass"},
        )

    assert response.status_code == 403
    assert response.json() == {"detail": "user account is inactive"}


async def test_auth_requests_reject_invalid_payloads() -> None:
    app = _app_with_auth_service(LoggingInAuthService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        missing_password = await client.post(
            "/api/v1/auth/login",
            json={"username": "alice"},
        )
        missing_refresh_token = await client.post(
            "/api/v1/auth/refresh",
            json={},
        )

    assert missing_password.status_code == 422
    assert missing_refresh_token.status_code == 422
