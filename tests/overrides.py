from collections.abc import AsyncIterator
from typing import cast

from dishka import Provider, Scope, provide

from app.db.redis.client import RedisClient
from app.db.sqlalchemy.session import DatabaseLifecycle
from app.services.article import ArticleService
from app.services.auth import AuthService
from app.services.user import UserService


class UserServiceOverride(Provider):
    def __init__(self, service: object) -> None:
        super().__init__()
        self._service = service

    @provide(scope=Scope.REQUEST, override=True)
    def user_service(self) -> UserService:
        return cast(UserService, self._service)


class AuthServiceOverride(Provider):
    def __init__(self, service: object) -> None:
        super().__init__()
        self._service = service

    @provide(scope=Scope.REQUEST, override=True)
    def auth_service(self) -> AuthService:
        return cast(AuthService, self._service)


class ArticleServiceOverride(Provider):
    def __init__(self, service: object) -> None:
        super().__init__()
        self._service = service

    @provide(scope=Scope.REQUEST, override=True)
    def article_service(self) -> ArticleService:
        return cast(ArticleService, self._service)


class DatabaseOverride(Provider):
    def __init__(self, database: DatabaseLifecycle) -> None:
        super().__init__()
        self._database = database

    @provide(scope=Scope.APP, override=True)
    async def database_lifecycle(self) -> AsyncIterator[DatabaseLifecycle]:
        try:
            yield self._database
        finally:
            await self._database.dispose()


class RedisClientOverride(Provider):
    def __init__(self, client: RedisClient) -> None:
        super().__init__()
        self._client = client

    @provide(scope=Scope.APP, override=True)
    async def redis_client(self) -> AsyncIterator[RedisClient]:
        try:
            yield self._client
        finally:
            await self._client.aclose()
