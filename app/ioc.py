from collections.abc import AsyncIterator, Sequence

from dishka import AsyncContainer, Provider, Scope, alias, make_async_container, provide
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.redis.client import RedisClient, create_redis_client
from app.db.sqlalchemy.session import Database, DatabaseLifecycle
from app.repositories.cache.online_article import OnlineArticleCache, RedisOnlineArticleCache
from app.repositories.cache.user import RedisUserCache, UserCache
from app.repositories.comment import CommentRepository
from app.repositories.dao.comment import CommentDao
from app.repositories.dao.making_article import MakingArticleDao
from app.repositories.dao.online_article import OnlineArticleDao
from app.repositories.dao.refresh_token import RefreshTokenDao
from app.repositories.dao.user import UserDao
from app.repositories.making_article import MakingArticleRepository
from app.repositories.online_article import OnlineArticleRepository
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.services.article import ArticleService
from app.services.auth import AuthService
from app.services.user import UserService


class AppProvider(Provider):
    @provide(scope=Scope.APP)
    async def database(self, settings: Settings) -> AsyncIterator[Database]:
        database = Database(settings)
        yield database
        await database.dispose()

    database_lifecycle = alias(source=Database, provides=DatabaseLifecycle)

    @provide(scope=Scope.APP)
    async def redis_client(self, settings: Settings) -> AsyncIterator[RedisClient]:
        client = create_redis_client(settings)
        yield client
        await client.aclose()

    @provide(scope=Scope.APP)
    def user_cache(self, client: RedisClient, settings: Settings) -> UserCache:
        return RedisUserCache(
            client,
            ttl_seconds=settings.redis_user_cache_ttl_seconds,
        )

    @provide(scope=Scope.APP)
    def online_article_cache(
        self,
        client: RedisClient,
        settings: Settings,
    ) -> OnlineArticleCache:
        return RedisOnlineArticleCache(
            client,
            ttl_seconds=settings.redis_online_article_cache_ttl_seconds,
        )

    @provide(scope=Scope.REQUEST)
    async def session(self, database: Database) -> AsyncIterator[AsyncSession]:
        async with database.session_factory() as session:
            yield session


class UserProvider(Provider):
    scope = Scope.REQUEST

    user_dao = provide(UserDao)
    user_repository = provide(UserRepository)
    user_service = provide(UserService)


class AuthProvider(Provider):
    scope = Scope.REQUEST

    refresh_token_dao = provide(RefreshTokenDao)
    refresh_token_repository = provide(RefreshTokenRepository)
    auth_service = provide(AuthService)


class ArticleProvider(Provider):
    scope = Scope.REQUEST

    making_article_dao = provide(MakingArticleDao)
    online_article_dao = provide(OnlineArticleDao)
    comment_dao = provide(CommentDao)
    making_article_repository = provide(MakingArticleRepository)
    online_article_repository = provide(OnlineArticleRepository)
    comment_repository = provide(CommentRepository)
    article_service = provide(ArticleService)


def make_container(
    settings: Settings | None = None,
    extra_providers: Sequence[Provider] = (),
) -> AsyncContainer:
    resolved_settings = settings or Settings()
    return make_async_container(
        AppProvider(),
        UserProvider(),
        AuthProvider(),
        ArticleProvider(),
        *extra_providers,
        context={Settings: resolved_settings},
    )
