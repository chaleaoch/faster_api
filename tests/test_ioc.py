from app.core.config import Settings
from app.ioc import make_container
from app.services.article import ArticleService
from app.services.auth import AuthService
from app.services.user import UserService
from tests.overrides import ArticleServiceOverride, AuthServiceOverride, UserServiceOverride


async def test_container_can_provide_user_service_without_fastapi() -> None:
    service = object()
    container = make_container(
        Settings(_env_file=None, create_tables_on_startup=False),
        extra_providers=[UserServiceOverride(service)],
    )

    async with container() as request_container:
        resolved = await request_container.get(UserService)

    await container.close()
    assert resolved is service


async def test_container_can_provide_auth_service_without_fastapi() -> None:
    service = object()
    container = make_container(
        Settings(_env_file=None, create_tables_on_startup=False),
        extra_providers=[AuthServiceOverride(service)],
    )

    async with container() as request_container:
        resolved = await request_container.get(AuthService)

    await container.close()
    assert resolved is service


async def test_container_can_provide_article_service_without_fastapi() -> None:
    service = object()
    container = make_container(
        Settings(_env_file=None, create_tables_on_startup=False),
        extra_providers=[ArticleServiceOverride(service)],
    )

    async with container() as request_container:
        resolved = await request_container.get(ArticleService)

    await container.close()
    assert resolved is service
