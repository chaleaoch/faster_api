from app.repositories.cache.user import UserCache
from app.repositories.dao.user import UserDao
from app.schemas.user import AccountCredentials, UserCreate, UserDO, UserUpdate


class UserRepository:
    def __init__(self, dao: UserDao, cache: UserCache) -> None:
        self._dao = dao
        self._cache = cache

    async def get_by_id(self, user_id: int) -> UserDO | None:
        cached_user = await self._cache.get(user_id)
        if cached_user is not None:
            return cached_user
        user = await self._dao.get_by_id(user_id)
        if user is None:
            return None
        await self._cache.set(user)
        return user

    async def load_by_id(self, user_id: int) -> UserDO | None:
        return await self._dao.get_by_id(user_id)

    async def get_by_username(self, username: str) -> UserDO | None:
        return await self._dao.get_by_username(username)

    async def get_by_email(self, email: str) -> UserDO | None:
        return await self._dao.get_by_email(email)

    async def get_credentials_by_username(self, username: str) -> AccountCredentials | None:
        return await self._dao.get_credentials_by_username(username)

    async def list(self, *, offset: int, limit: int) -> tuple[list[UserDO], int]:
        return await self._dao.list(offset=offset, limit=limit)

    async def add(self, user_data: UserCreate, password_hash: str) -> UserDO:
        user = await self._dao.add(user_data, password_hash)
        await self.remember(user)
        return user

    async def save(self, user_id: int, user_data: UserUpdate) -> UserDO | None:
        user = await self._dao.save(user_id, user_data)
        if user is not None:
            await self.remember(user)
        return user

    async def delete(self, user_id: int) -> None:
        await self._dao.delete(user_id)
        await self.forget(user_id)

    async def remember(self, user: UserDO) -> None:
        await self._cache.set(user)

    async def forget(self, user_id: int) -> None:
        await self._cache.delete(user_id)
