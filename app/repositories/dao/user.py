from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.redis.client import RedisClient
from app.models.user import User
from app.schemas.user import AccountCredentials, UserCreate, UserDO, UserUpdate


class UserDao:
    def __init__(self, session: AsyncSession, redis_client: RedisClient) -> None:
        self._session = session
        self._redis_client = redis_client

    async def get_by_id(self, user_id: int) -> UserDO | None:
        user = await self._session.get(User, user_id)
        return UserDO.model_validate(user) if user is not None else None

    async def get_by_username(self, username: str) -> UserDO | None:
        users = await self._session.scalars(select(User).where(User.username == username))
        user = users.one_or_none()
        return UserDO.model_validate(user) if user is not None else None

    async def get_credentials_by_username(self, username: str) -> AccountCredentials | None:
        users = await self._session.scalars(select(User).where(User.username == username))
        user = users.one_or_none()
        if user is None:
            return None
        return AccountCredentials(
            id=user.id,
            username=user.username,
            password_hash=user.password_hash,
            is_active=user.is_active,
        )

    async def get_by_email(self, email: str) -> UserDO | None:
        users = await self._session.scalars(select(User).where(User.email == email))
        user = users.one_or_none()
        return UserDO.model_validate(user) if user is not None else None

    async def list(self, *, offset: int, limit: int) -> tuple[list[UserDO], int]:
        users = await self._session.scalars(
            select(User).order_by(User.id).offset(offset).limit(limit),
        )
        total_result = await self._session.execute(select(func.count(User.id)))
        return (
            [UserDO.model_validate(user) for user in users.all()],
            int(total_result.scalar_one()),
        )

    async def add(self, user_data: UserCreate, password_hash: str) -> UserDO:
        user = User(
            username=user_data.username,
            email=str(user_data.email),
            password_hash=password_hash,
            is_active=user_data.is_active,
        )
        try:
            self._session.add(user)
            await self._session.flush()
            await self._session.refresh(user)
            user_do = UserDO.model_validate(user)
            await self._session.commit()
            return user_do
        except Exception:
            await self._session.rollback()
            raise

    async def save(self, user_id: int, user_data: UserUpdate) -> UserDO | None:
        try:
            user = await self._session.get(User, user_id)
            if user is None:
                return None
            if "username" in user_data.model_fields_set:
                assert user_data.username is not None
                user.username = user_data.username
            if "email" in user_data.model_fields_set:
                assert user_data.email is not None
                user.email = str(user_data.email)
            if "is_active" in user_data.model_fields_set:
                assert user_data.is_active is not None
                user.is_active = user_data.is_active
            await self._session.flush()
            await self._session.refresh(user)
            user_do = UserDO.model_validate(user)
            await self._session.commit()
            return user_do
        except Exception:
            await self._session.rollback()
            raise

    async def delete(self, user_id: int) -> None:
        try:
            user = await self._session.get(User, user_id)
            if user is None:
                return
            await self._session.delete(user)
            await self._session.commit()
        except Exception:
            await self._session.rollback()
            raise
