from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.exceptions import UserConflictError, UserNotFoundError
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate, UserDO, UserUpdate


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    async def get_user(self, user_id: int) -> UserDO:
        user = await self._repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        return user

    async def list_users(self, *, offset: int, limit: int) -> tuple[list[UserDO], int]:
        return await self._repository.list(offset=offset, limit=limit)

    async def update_user(self, user_id: int, user_data: UserUpdate) -> UserDO:
        user = await self._repository.load_by_id(user_id)
        if user is None:
            raise UserNotFoundError(user_id)

        if "username" in user_data.model_fields_set:
            assert user_data.username is not None
            existing_user = await self._repository.get_by_username(user_data.username)
            if existing_user is not None and existing_user.id != user_id:
                raise UserConflictError("username")

        if "email" in user_data.model_fields_set:
            assert user_data.email is not None
            existing_user = await self._repository.get_by_email(str(user_data.email))
            if existing_user is not None and existing_user.id != user_id:
                raise UserConflictError("email")

        try:
            updated_user = await self._repository.save(user_id, user_data)
        except IntegrityError as exc:
            raise UserConflictError() from exc
        if updated_user is None:
            raise UserNotFoundError(user_id)
        return updated_user

    async def delete_user(self, user_id: int) -> None:
        user = await self._repository.load_by_id(user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        await self._repository.delete(user_id)

    async def create_user(self, user_data: UserCreate) -> UserDO:
        if await self._repository.get_by_username(user_data.username) is not None:
            raise UserConflictError("username")
        email = str(user_data.email)
        if await self._repository.get_by_email(email) is not None:
            raise UserConflictError("email")

        try:
            return await self._repository.add(
                user_data,
                hash_password(user_data.password),
            )
        except IntegrityError as exc:
            raise UserConflictError() from exc
