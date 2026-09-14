from datetime import UTC, datetime, timedelta

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
    verify_password,
)
from app.exceptions import InactiveAccountError, InvalidCredentialsError
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, RefreshRequest, TokenPair


class AuthService:
    def __init__(
        self,
        user_repository: UserRepository,
        refresh_token_repository: RefreshTokenRepository,
        settings: Settings,
    ) -> None:
        self._users = user_repository
        self._refresh_tokens = refresh_token_repository
        self._settings = settings

    async def login(self, credentials: LoginRequest) -> TokenPair:
        account = await self._users.get_credentials_by_username(credentials.username)
        if account is None or not verify_password(credentials.password, account.password_hash):
            raise InvalidCredentialsError
        if not account.is_active:
            raise InactiveAccountError
        return await self._issue_token_pair(account.id)

    async def refresh(self, request: RefreshRequest) -> TokenPair:
        new_refresh_token = generate_refresh_token()
        rotated = await self._refresh_tokens.rotate(
            hash_refresh_token(request.refresh_token),
            hash_refresh_token(new_refresh_token),
            self._refresh_expiry(),
        )
        if rotated is None:
            raise InvalidCredentialsError
        return TokenPair(
            access_token=create_access_token(rotated.user_id, self._settings),
            refresh_token=new_refresh_token,
        )

    async def logout(self, request: RefreshRequest) -> None:
        await self._refresh_tokens.revoke(hash_refresh_token(request.refresh_token))

    async def _issue_token_pair(self, user_id: int) -> TokenPair:
        refresh_token = generate_refresh_token()
        await self._refresh_tokens.add(
            user_id,
            hash_refresh_token(refresh_token),
            self._refresh_expiry(),
        )
        return TokenPair(
            access_token=create_access_token(user_id, self._settings),
            refresh_token=refresh_token,
        )

    def _refresh_expiry(self) -> datetime:
        return datetime.now(UTC).replace(tzinfo=None) + timedelta(
            seconds=self._settings.refresh_token_ttl_seconds,
        )
