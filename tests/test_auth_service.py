from datetime import UTC, datetime, timedelta
from typing import cast

import jwt
import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.core.security import hash_password, hash_refresh_token
from app.exceptions import InactiveAccountError, InvalidCredentialsError
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, RefreshRequest, RefreshTokenRecord
from app.schemas.user import AccountCredentials
from app.services.auth import AuthService


def auth_settings() -> Settings:
    return Settings(
        _env_file=None,
        create_tables_on_startup=False,
        access_token_secret=SecretStr("test-access-secret-32-bytes-long!"),
        access_token_ttl_seconds=86400,
        refresh_token_ttl_seconds=604800,
    )


class FakeUserRepository:
    def __init__(self, account: AccountCredentials | None = None) -> None:
        self.account = account

    async def get_credentials_by_username(self, username: str) -> AccountCredentials | None:
        if self.account is None or self.account.username != username:
            return None
        return self.account


class FakeRefreshTokenRepository:
    def __init__(self, now: datetime | None = None) -> None:
        self.now = now or datetime.now(UTC).replace(tzinfo=None)
        self.tokens: list[RefreshTokenRecord] = []
        self._next_id = 1

    def _usable(self, token_hash: str) -> RefreshTokenRecord | None:
        for token in self.tokens:
            if (
                token.token_hash == token_hash
                and token.revoked_at is None
                and token.expires_at > self.now
            ):
                return token
        return None

    async def add(self, user_id: int, token_hash: str, expires_at: datetime) -> None:
        self.tokens.append(
            RefreshTokenRecord(
                id=self._next_id,
                user_id=user_id,
                token_hash=token_hash,
                expires_at=expires_at,
                revoked_at=None,
            ),
        )
        self._next_id += 1

    async def rotate(
        self,
        old_token_hash: str,
        new_token_hash: str,
        expires_at: datetime,
    ) -> RefreshTokenRecord | None:
        old = self._usable(old_token_hash)
        if old is None:
            return None
        old.revoked_at = self.now
        new = RefreshTokenRecord(
            id=self._next_id,
            user_id=old.user_id,
            token_hash=new_token_hash,
            expires_at=expires_at,
            revoked_at=None,
        )
        self.tokens.append(new)
        self._next_id += 1
        return new

    async def revoke(self, token_hash: str) -> None:
        for token in self.tokens:
            if token.token_hash == token_hash and token.revoked_at is None:
                token.revoked_at = self.now
                return


def make_service(
    users: FakeUserRepository,
    refresh_tokens: FakeRefreshTokenRepository,
    settings: Settings | None = None,
) -> AuthService:
    return AuthService(
        cast(UserRepository, users),
        cast(RefreshTokenRepository, refresh_tokens),
        settings or auth_settings(),
    )


def active_alice() -> AccountCredentials:
    return AccountCredentials(
        id=7,
        username="alice",
        password_hash=hash_password("s3cret-pass"),
        is_active=True,
    )


async def test_login_issues_access_and_refresh_tokens() -> None:
    users = FakeUserRepository(active_alice())
    refresh_tokens = FakeRefreshTokenRepository()
    settings = auth_settings()
    service = make_service(users, refresh_tokens, settings)

    pair = await service.login(LoginRequest(username="alice", password="s3cret-pass"))

    payload = jwt.decode(
        pair.access_token,
        settings.access_token_secret.get_secret_value(),
        algorithms=["HS256"],
    )
    stored = refresh_tokens.tokens[0]
    assert pair.token_type == "bearer"
    assert payload["sub"] == "7"
    assert payload["exp"] - payload["iat"] == 86400
    assert stored.token_hash != pair.refresh_token
    assert stored.token_hash == hash_refresh_token(pair.refresh_token)
    assert stored.user_id == 7
    assert stored.expires_at - refresh_tokens.now >= timedelta(days=6, hours=23)
    assert stored.expires_at - refresh_tokens.now <= timedelta(days=7, hours=1)


async def test_an_account_can_hold_multiple_refresh_tokens() -> None:
    users = FakeUserRepository(active_alice())
    refresh_tokens = FakeRefreshTokenRepository()
    service = make_service(users, refresh_tokens)

    first = await service.login(LoginRequest(username="alice", password="s3cret-pass"))
    second = await service.login(LoginRequest(username="alice", password="s3cret-pass"))

    assert first.refresh_token != second.refresh_token
    assert len(refresh_tokens.tokens) == 2
    assert all(token.revoked_at is None for token in refresh_tokens.tokens)


async def test_unknown_username_and_wrong_password_are_the_same_failure() -> None:
    users = FakeUserRepository(active_alice())
    refresh_tokens = FakeRefreshTokenRepository()
    service = make_service(users, refresh_tokens)

    with pytest.raises(InvalidCredentialsError, match="invalid credentials") as missing:
        await service.login(LoginRequest(username="missing", password="s3cret-pass"))
    with pytest.raises(InvalidCredentialsError, match="invalid credentials") as wrong:
        await service.login(LoginRequest(username="alice", password="wrong-pass"))

    assert str(missing.value) == str(wrong.value)
    assert refresh_tokens.tokens == []


async def test_inactive_account_cannot_log_in() -> None:
    users = FakeUserRepository(
        AccountCredentials(
            id=7,
            username="alice",
            password_hash=hash_password("s3cret-pass"),
            is_active=False,
        ),
    )
    refresh_tokens = FakeRefreshTokenRepository()
    service = make_service(users, refresh_tokens)

    with pytest.raises(InactiveAccountError):
        await service.login(LoginRequest(username="alice", password="s3cret-pass"))

    assert refresh_tokens.tokens == []


async def test_refresh_rotates_the_refresh_token_and_issues_a_new_access_token() -> None:
    users = FakeUserRepository(active_alice())
    refresh_tokens = FakeRefreshTokenRepository()
    settings = auth_settings()
    service = make_service(users, refresh_tokens, settings)
    original = await service.login(LoginRequest(username="alice", password="s3cret-pass"))

    rotated = await service.refresh(RefreshRequest(refresh_token=original.refresh_token))

    payload = jwt.decode(
        rotated.access_token,
        settings.access_token_secret.get_secret_value(),
        algorithms=["HS256"],
    )
    assert rotated.refresh_token != original.refresh_token
    assert payload["sub"] == "7"
    assert refresh_tokens.tokens[0].revoked_at is not None
    assert refresh_tokens.tokens[1].token_hash == hash_refresh_token(rotated.refresh_token)
    assert refresh_tokens.tokens[1].revoked_at is None


async def test_refresh_rejects_invalid_expired_and_revoked_tokens_the_same_way() -> None:
    users = FakeUserRepository(active_alice())
    refresh_tokens = FakeRefreshTokenRepository()
    service = make_service(users, refresh_tokens)
    original = await service.login(LoginRequest(username="alice", password="s3cret-pass"))
    await service.refresh(RefreshRequest(refresh_token=original.refresh_token))

    expired_tokens = FakeRefreshTokenRepository()
    expired_service = make_service(users, expired_tokens)
    expired = await expired_service.login(LoginRequest(username="alice", password="s3cret-pass"))
    expired_tokens.tokens[0].expires_at = expired_tokens.now - timedelta(seconds=1)

    with pytest.raises(InvalidCredentialsError) as unknown:
        await service.refresh(RefreshRequest(refresh_token="not-a-token"))
    with pytest.raises(InvalidCredentialsError) as revoked:
        await service.refresh(RefreshRequest(refresh_token=original.refresh_token))
    with pytest.raises(InvalidCredentialsError) as expired_error:
        await expired_service.refresh(RefreshRequest(refresh_token=expired.refresh_token))

    assert str(unknown.value) == str(revoked.value) == str(expired_error.value)


async def test_logout_revokes_the_current_refresh_token() -> None:
    users = FakeUserRepository(active_alice())
    refresh_tokens = FakeRefreshTokenRepository()
    service = make_service(users, refresh_tokens)
    pair = await service.login(LoginRequest(username="alice", password="s3cret-pass"))

    await service.logout(RefreshRequest(refresh_token=pair.refresh_token))

    assert refresh_tokens.tokens[0].revoked_at is not None
    with pytest.raises(InvalidCredentialsError):
        await service.refresh(RefreshRequest(refresh_token=pair.refresh_token))


async def test_logout_of_an_already_revoked_refresh_token_succeeds() -> None:
    users = FakeUserRepository(active_alice())
    refresh_tokens = FakeRefreshTokenRepository()
    service = make_service(users, refresh_tokens)
    pair = await service.login(LoginRequest(username="alice", password="s3cret-pass"))
    await service.logout(RefreshRequest(refresh_token=pair.refresh_token))

    await service.logout(RefreshRequest(refresh_token=pair.refresh_token))

    assert refresh_tokens.tokens[0].revoked_at is not None
