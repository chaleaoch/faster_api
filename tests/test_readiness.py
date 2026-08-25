import pytest
from dishka import Provider
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.main import create_app
from tests.overrides import DatabaseOverride, RedisClientOverride


class FakeDatabase:
    def __init__(self, *, available: bool = True, schema_error: bool = False) -> None:
        self.available = available
        self.schema_error = schema_error
        self.schema_created = False
        self.disposed = False

    async def create_schema(self) -> None:
        self.schema_created = True
        if self.schema_error:
            raise SQLAlchemyError("schema creation failed")

    async def ping(self) -> None:
        if not self.available:
            raise SQLAlchemyError("database unavailable")

    async def dispose(self) -> None:
        self.disposed = True


class FakeRedisClient:
    def __init__(self) -> None:
        self.closed = False

    async def aclose(self) -> None:
        self.closed = True

    async def get(self, key: str) -> None:
        return None

    async def set(self, key: str, value: str, *, ex: int) -> bool:
        return True

    async def delete(self, key: str) -> int:
        return 0


def _app(
    *,
    settings: Settings,
    database: FakeDatabase,
    redis_client: FakeRedisClient | None = None,
) -> FastAPI:
    extra: list[Provider] = [DatabaseOverride(database)]
    if redis_client is not None:
        extra.append(RedisClientOverride(redis_client))
    return create_app(settings, extra_providers=extra)


async def test_ready_reports_database_is_available() -> None:
    database = FakeDatabase()
    app = _app(
        settings=Settings(_env_file=None, create_tables_on_startup=False),
        database=database,
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


async def test_ready_reports_database_is_unavailable() -> None:
    database = FakeDatabase(available=False)
    app = _app(
        settings=Settings(_env_file=None, create_tables_on_startup=False),
        database=database,
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "database unavailable"}


async def test_lifespan_creates_schema_and_disposes_database() -> None:
    database = FakeDatabase()
    app = _app(
        settings=Settings(_env_file=None, create_tables_on_startup=True),
        database=database,
    )

    async with app.router.lifespan_context(app):
        assert database.schema_created is True
        assert database.disposed is False

    assert database.disposed is True


async def test_lifespan_disposes_database_when_schema_creation_fails() -> None:
    database = FakeDatabase(schema_error=True)
    app = _app(
        settings=Settings(_env_file=None, create_tables_on_startup=True),
        database=database,
    )

    with pytest.raises(SQLAlchemyError, match="schema creation failed"):
        async with app.router.lifespan_context(app):
            pytest.fail("application must not start after schema creation fails")

    assert database.schema_created is True
    assert database.disposed is True


async def test_lifespan_closes_shared_redis_client() -> None:
    database = FakeDatabase()
    redis_client = FakeRedisClient()
    app = _app(
        settings=Settings(_env_file=None, create_tables_on_startup=False),
        database=database,
        redis_client=redis_client,
    )

    async with app.router.lifespan_context(app):
        assert redis_client.closed is False

    assert redis_client.closed is True
