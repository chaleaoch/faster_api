from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from starlette.responses import JSONResponse

from app.api.routes.health import router as health_router
from app.api.routes.users import router as users_router
from app.core.config import Settings
from app.db.redis.client import RedisClient, create_redis_client
from app.db.sqlalchemy.session import Database, DatabaseLifecycle
from app.exceptions import UserConflictError, UserNotFoundError


def create_app(
    settings: Settings | None = None,
    *,
    database: DatabaseLifecycle | None = None,
    redis_client: RedisClient | None = None,
) -> FastAPI:
    resolved_settings = settings or Settings()
    resolved_database = database or Database(resolved_settings)
    resolved_redis_client = redis_client or create_redis_client(resolved_settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
        try:
            if resolved_settings.create_tables_on_startup:
                await resolved_database.create_schema()
            yield
        finally:
            try:
                await resolved_redis_client.aclose()
            finally:
                await resolved_database.dispose()

    app = FastAPI(title=resolved_settings.app_name, lifespan=lifespan)
    app.state.settings = resolved_settings
    app.state.database = resolved_database
    app.state.redis_client = resolved_redis_client
    app.include_router(health_router)
    app.include_router(users_router)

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

    return app
