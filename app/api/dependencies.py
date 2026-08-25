from collections.abc import AsyncGenerator
from typing import Annotated, cast

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.redis.client import RedisClient
from app.db.sqlalchemy.session import Database, DatabaseLifecycle
from app.repositories.cache.user import RedisUserCache, UserCache
from app.repositories.dao.user import UserDao
from app.repositories.user import UserRepository
from app.services.user import UserService


async def get_database(request: Request) -> DatabaseLifecycle:
    return cast(DatabaseLifecycle, request.app.state.database)


async def get_db(request: Request) -> AsyncGenerator[AsyncSession, None]:
    database = cast(Database, request.app.state.database)
    async with database.session_factory() as session:
        yield session


async def get_redis_client(request: Request) -> RedisClient:
    return cast(RedisClient, request.app.state.redis_client)


async def get_user_cache(
    request: Request,
    client: Annotated[RedisClient, Depends(get_redis_client)],
) -> UserCache:
    settings = cast(Settings, request.app.state.settings)
    return RedisUserCache(
        client,
        ttl_seconds=settings.redis_user_cache_ttl_seconds,
    )


async def get_user_dao(
    session: Annotated[AsyncSession, Depends(get_db)],
    client: Annotated[RedisClient, Depends(get_redis_client)],
) -> UserDao:
    return UserDao(session, client)


async def get_user_repository(
    dao: Annotated[UserDao, Depends(get_user_dao)],
    cache: Annotated[UserCache, Depends(get_user_cache)],
) -> UserRepository:
    return UserRepository(dao, cache)


async def get_user_service(
    repository: Annotated[UserRepository, Depends(get_user_repository)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> UserService:
    return UserService(repository, session)
