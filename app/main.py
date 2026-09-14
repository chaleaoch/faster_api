from collections.abc import AsyncGenerator, Sequence
from contextlib import asynccontextmanager

from dishka import Provider
from dishka.integrations.fastapi import FastapiProvider, setup_dishka
from fastapi import FastAPI, Request, status
from starlette.responses import JSONResponse

from app.api.current_account import CurrentAccountProvider
from app.api.routes.articles import router as articles_router
from app.api.routes.auth import router as auth_router
from app.api.routes.health import router as health_router
from app.api.routes.published_articles import router as published_articles_router
from app.api.routes.users import router as users_router
from app.core.config import Settings
from app.db.redis.client import RedisClient
from app.db.sqlalchemy.session import DatabaseLifecycle
from app.exceptions import (
    ArticleNotFoundError,
    CommentNotFoundError,
    InactiveAccountError,
    InvalidCredentialsError,
    UserConflictError,
    UserNotFoundError,
)
from app.ioc import make_container


def create_app(
    settings: Settings | None = None,
    *,
    extra_providers: Sequence[Provider] = (),
) -> FastAPI:
    resolved_settings = settings or Settings()
    container = make_container(
        resolved_settings,
        extra_providers=(FastapiProvider(), CurrentAccountProvider(), *extra_providers),
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
        try:
            resolved_settings = await container.get(Settings)
            database = await container.get(DatabaseLifecycle)
            await container.get(RedisClient)
            if resolved_settings.create_tables_on_startup:
                await database.create_schema()
            yield
        finally:
            await container.close()

    app = FastAPI(title=resolved_settings.app_name, lifespan=lifespan)
    app.include_router(health_router)
    app.include_router(users_router)
    app.include_router(auth_router)
    app.include_router(articles_router)
    app.include_router(published_articles_router)
    setup_dishka(container, app)

    @app.exception_handler(ArticleNotFoundError)
    async def article_not_found_handler(_: Request, exc: ArticleNotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(CommentNotFoundError)
    async def comment_not_found_handler(_: Request, exc: CommentNotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(UserNotFoundError)
    async def user_not_found_handler(_: Request, exc: UserNotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(UserConflictError)
    async def user_conflict_handler(_: Request, exc: UserConflictError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(InvalidCredentialsError)
    async def invalid_credentials_handler(
        _: Request,
        exc: InvalidCredentialsError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": str(exc)},
        )

    @app.exception_handler(InactiveAccountError)
    async def inactive_account_handler(_: Request, exc: InactiveAccountError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": str(exc)},
        )

    return app
