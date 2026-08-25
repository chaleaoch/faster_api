from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.main import create_app


async def test_health_reports_application_is_alive() -> None:
    app = create_app(Settings(_env_file=None, create_tables_on_startup=False))

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_openapi_lists_health_and_user_account_routes() -> None:
    app = create_app(Settings(_env_file=None, create_tables_on_startup=False))

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/health" in paths
    assert "/ready" in paths
    assert "/api/v1/users" in paths
    assert "/api/v1/users/{user_id}" in paths
