from datetime import UTC, datetime, timedelta

import jwt
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.security import create_access_token
from app.exceptions import ArticleNotFoundError
from app.main import create_app
from app.schemas.article import ArticleCreate, ArticleResponse, ArticleUpdate
from tests.overrides import ArticleServiceOverride


def _settings() -> Settings:
    return Settings(_env_file=None, create_tables_on_startup=False)


def _app_with_article_service(service: object) -> FastAPI:
    return create_app(
        _settings(),
        extra_providers=[ArticleServiceOverride(service)],
    )


def _bearer(user_id: int = 7) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user_id, _settings())}"}


def sample_article(**overrides: object) -> ArticleResponse:
    payload: dict[str, object] = {
        "id": 1,
        "title": "Hello",
        "content": "World",
        "status": "unpublished",
        "author_id": 7,
        "author_username": "alice",
        "created_at": datetime(2026, 9, 14, 3, 0, tzinfo=UTC),
        "updated_at": datetime(2026, 9, 14, 3, 0, tzinfo=UTC),
    }
    payload.update(overrides)
    return ArticleResponse.model_validate(payload)


class UnusedArticleService:
    pass


class CreatingArticleService:
    async def create_article(self, author_id: int, article_data: ArticleCreate) -> ArticleResponse:
        return sample_article(
            title=article_data.title,
            content=article_data.content,
            author_id=author_id,
        )


class ListingArticleService:
    async def list_articles(
        self,
        author_id: int,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[ArticleResponse], int]:
        return (
            [sample_article(id=6, author_id=author_id)],
            21,
        )


class ReadingArticleService:
    async def get_article(self, article_id: int, author_id: int) -> ArticleResponse:
        return sample_article(id=article_id, author_id=author_id)


class MissingArticleService:
    async def get_article(self, article_id: int, author_id: int) -> ArticleResponse:
        raise ArticleNotFoundError(article_id)

    async def update_article(
        self,
        article_id: int,
        author_id: int,
        article_data: ArticleUpdate,
    ) -> ArticleResponse:
        raise ArticleNotFoundError(article_id)

    async def publish_article(self, article_id: int, author_id: int) -> ArticleResponse:
        raise ArticleNotFoundError(article_id)

    async def hide_article(self, article_id: int, author_id: int) -> ArticleResponse:
        raise ArticleNotFoundError(article_id)

    async def get_published_article(self, article_id: int) -> ArticleResponse:
        raise ArticleNotFoundError(article_id)


class UpdatingArticleService:
    async def update_article(
        self,
        article_id: int,
        author_id: int,
        article_data: ArticleUpdate,
    ) -> ArticleResponse:
        return sample_article(
            id=article_id,
            author_id=author_id,
            title=article_data.title or "Hello",
            content=article_data.content or "World",
            status="unpublished",
            updated_at=datetime(2026, 9, 14, 4, 0, tzinfo=UTC),
        )


class PublishingArticleService:
    async def publish_article(self, article_id: int, author_id: int) -> ArticleResponse:
        return sample_article(
            id=article_id,
            author_id=author_id,
            status="published",
            updated_at=datetime(2026, 9, 14, 5, 0, tzinfo=UTC),
        )


class HidingArticleService:
    async def hide_article(self, article_id: int, author_id: int) -> ArticleResponse:
        return sample_article(
            id=article_id,
            author_id=author_id,
            status="hidden",
            updated_at=datetime(2026, 9, 14, 6, 0, tzinfo=UTC),
        )


class HiddenFromReadersArticleService:
    def __init__(self) -> None:
        self._hidden_ids: set[int] = set()

    async def hide_article(self, article_id: int, author_id: int) -> ArticleResponse:
        self._hidden_ids.add(article_id)
        return sample_article(
            id=article_id,
            author_id=author_id,
            status="hidden",
            updated_at=datetime(2026, 9, 14, 6, 0, tzinfo=UTC),
        )

    async def get_published_article(self, article_id: int) -> ArticleResponse:
        if article_id in self._hidden_ids:
            raise ArticleNotFoundError(article_id)
        return sample_article(
            id=article_id,
            status="published",
            updated_at=datetime(2026, 9, 14, 5, 0, tzinfo=UTC),
        )


class ReadingPublishedArticleService:
    async def get_published_article(self, article_id: int) -> ArticleResponse:
        return sample_article(
            id=article_id,
            status="published",
            updated_at=datetime(2026, 9, 14, 5, 0, tzinfo=UTC),
        )


class ListingPublishedArticleService:
    async def list_published_articles(
        self,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[ArticleResponse], int]:
        return (
            [
                sample_article(
                    id=6,
                    status="published",
                    updated_at=datetime(2026, 9, 14, 5, 0, tzinfo=UTC),
                )
            ],
            21,
        )


async def test_creating_a_making_copy_without_an_access_token_is_unauthorized() -> None:
    app = _app_with_article_service(UnusedArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/articles",
            json={"title": "Hello", "content": "World"},
        )

    assert response.status_code == 401


async def test_invalid_or_expired_access_token_is_unauthorized() -> None:
    app = _app_with_article_service(UnusedArticleService())
    settings = _settings()
    expired = jwt.encode(
        {
            "sub": "7",
            "iat": int((datetime.now(UTC) - timedelta(days=2)).timestamp()),
            "exp": int((datetime.now(UTC) - timedelta(days=1)).timestamp()),
        },
        settings.access_token_secret.get_secret_value(),
        algorithm="HS256",
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        invalid = await client.post(
            "/api/v1/articles",
            json={"title": "Hello", "content": "World"},
            headers={"Authorization": "Bearer not-a-token"},
        )
        expired_response = await client.post(
            "/api/v1/articles",
            json={"title": "Hello", "content": "World"},
            headers={"Authorization": f"Bearer {expired}"},
        )

    assert invalid.status_code == 401
    assert expired_response.status_code == 401
    assert invalid.json() == expired_response.json()


async def test_current_account_can_create_an_unpublished_making_copy() -> None:
    app = _app_with_article_service(CreatingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/articles",
            json={"title": "  Hello  ", "content": "  World  "},
            headers=_bearer(7),
        )

    assert response.status_code == 201
    body = response.json()
    assert body == {
        "id": 1,
        "title": "Hello",
        "content": "World",
        "status": "unpublished",
        "author_id": 7,
        "author_username": "alice",
        "created_at": "2026-09-14T03:00:00Z",
        "updated_at": "2026-09-14T03:00:00Z",
    }
    assert "email" not in body
    assert "author_email" not in body


async def test_making_copy_fields_must_be_nonempty_and_within_length_limits() -> None:
    app = _app_with_article_service(CreatingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        blank_title = await client.post(
            "/api/v1/articles",
            json={"title": "   ", "content": "World"},
            headers=_bearer(),
        )
        blank_content = await client.post(
            "/api/v1/articles",
            json={"title": "Hello", "content": "   "},
            headers=_bearer(),
        )
        long_title = await client.post(
            "/api/v1/articles",
            json={"title": "你" * 129, "content": "World"},
            headers=_bearer(),
        )
        long_content = await client.post(
            "/api/v1/articles",
            json={"title": "Hello", "content": "a" * 65536},
            headers=_bearer(),
        )

    assert blank_title.status_code == 422
    assert blank_content.status_code == 422
    assert long_title.status_code == 422
    assert long_content.status_code == 422


async def test_current_account_can_page_through_own_making_copies() -> None:
    app = _app_with_article_service(ListingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/articles?offset=5&limit=10", headers=_bearer(7))

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 21
    assert body["offset"] == 5
    assert body["limit"] == 10
    assert body["items"][0]["id"] == 6
    assert body["items"][0]["author_id"] == 7
    assert body["items"][0]["status"] == "unpublished"
    assert body["items"][0]["content"] == "World"
    assert "email" not in body["items"][0]


async def test_making_copy_list_uses_defaults_and_rejects_an_excessive_limit() -> None:
    app = _app_with_article_service(ListingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        default_response = await client.get("/api/v1/articles", headers=_bearer())
        invalid_response = await client.get("/api/v1/articles?limit=101", headers=_bearer())
        missing_token = await client.get("/api/v1/articles")

    assert default_response.status_code == 200
    assert default_response.json()["offset"] == 0
    assert default_response.json()["limit"] == 20
    assert invalid_response.status_code == 422
    assert missing_token.status_code == 401


async def test_current_account_can_open_own_making_copy() -> None:
    app = _app_with_article_service(ReadingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/articles/3", headers=_bearer(7))

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 3
    assert body["author_id"] == 7
    assert body["author_username"] == "alice"
    assert body["status"] == "unpublished"
    assert "email" not in body


async def test_opening_someone_elses_making_copy_is_not_found() -> None:
    app = _app_with_article_service(MissingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/articles/3", headers=_bearer(8))

    assert response.status_code == 404
    assert response.json() == {"detail": "article 3 not found"}


async def test_opening_a_making_copy_without_an_access_token_is_unauthorized() -> None:
    app = _app_with_article_service(ReadingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/articles/3")

    assert response.status_code == 401


async def test_current_account_can_update_making_copy_title_and_content() -> None:
    app = _app_with_article_service(UpdatingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.patch(
            "/api/v1/articles/3",
            json={"title": "  Next  ", "content": "  Draft  "},
            headers=_bearer(7),
        )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 3
    assert body["title"] == "Next"
    assert body["content"] == "Draft"
    assert body["status"] == "unpublished"
    assert body["author_id"] == 7
    assert body["updated_at"] == "2026-09-14T04:00:00Z"


async def test_updating_someone_elses_making_copy_is_not_found() -> None:
    app = _app_with_article_service(MissingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.patch(
            "/api/v1/articles/3",
            json={"title": "Nope"},
            headers=_bearer(8),
        )

    assert response.status_code == 404


async def test_updating_a_making_copy_without_an_access_token_is_unauthorized() -> None:
    app = _app_with_article_service(UpdatingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.patch("/api/v1/articles/3", json={"title": "Nope"})

    assert response.status_code == 401


async def test_updating_making_copy_fields_rejects_blank_values_and_nulls() -> None:
    app = _app_with_article_service(UpdatingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        blank = await client.patch(
            "/api/v1/articles/3",
            json={"title": "   "},
            headers=_bearer(),
        )
        null_content = await client.patch(
            "/api/v1/articles/3",
            json={"content": None},
            headers=_bearer(),
        )
        long_title = await client.patch(
            "/api/v1/articles/3",
            json={"title": "你" * 129},
            headers=_bearer(),
        )
        long_content = await client.patch(
            "/api/v1/articles/3",
            json={"content": "a" * 65536},
            headers=_bearer(),
        )

    assert blank.status_code == 422
    assert null_content.status_code == 422
    assert long_title.status_code == 422
    assert long_content.status_code == 422


async def test_articles_have_no_delete_interface() -> None:
    app = _app_with_article_service(UnusedArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.delete("/api/v1/articles/3", headers=_bearer())

    assert response.status_code == 405


async def test_publishing_a_making_copy_without_an_access_token_is_unauthorized() -> None:
    app = _app_with_article_service(UnusedArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post("/api/v1/articles/3/publish")

    assert response.status_code == 401


async def test_current_account_can_publish_own_making_copy() -> None:
    app = _app_with_article_service(PublishingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post("/api/v1/articles/3/publish", headers=_bearer(7))

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "id": 3,
        "title": "Hello",
        "content": "World",
        "status": "published",
        "author_id": 7,
        "author_username": "alice",
        "created_at": "2026-09-14T03:00:00Z",
        "updated_at": "2026-09-14T05:00:00Z",
    }
    assert "email" not in body
    assert "author_email" not in body


async def test_publishing_someone_elses_making_copy_is_not_found() -> None:
    app = _app_with_article_service(MissingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post("/api/v1/articles/3/publish", headers=_bearer(8))

    assert response.status_code == 404
    assert response.json() == {"detail": "article 3 not found"}


async def test_hiding_a_making_copy_without_an_access_token_is_unauthorized() -> None:
    app = _app_with_article_service(UnusedArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post("/api/v1/articles/3/hide")

    assert response.status_code == 401


async def test_current_account_can_hide_own_making_copy() -> None:
    app = _app_with_article_service(HidingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post("/api/v1/articles/3/hide", headers=_bearer(7))

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "id": 3,
        "title": "Hello",
        "content": "World",
        "status": "hidden",
        "author_id": 7,
        "author_username": "alice",
        "created_at": "2026-09-14T03:00:00Z",
        "updated_at": "2026-09-14T06:00:00Z",
    }
    assert "email" not in body
    assert "author_email" not in body


async def test_hiding_someone_elses_making_copy_is_not_found() -> None:
    app = _app_with_article_service(MissingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post("/api/v1/articles/3/hide", headers=_bearer(8))

    assert response.status_code == 404
    assert response.json() == {"detail": "article 3 not found"}


async def test_reader_cannot_open_an_article_after_it_is_hidden() -> None:
    app = _app_with_article_service(HiddenFromReadersArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        before = await client.get("/api/v1/published-articles/3")
        hide = await client.post("/api/v1/articles/3/hide", headers=_bearer(7))
        after = await client.get("/api/v1/published-articles/3")

    assert before.status_code == 200
    assert hide.status_code == 200
    assert hide.json()["status"] == "hidden"
    assert after.status_code == 404
    assert after.json() == {"detail": "article 3 not found"}


async def test_reader_can_open_published_article_without_an_access_token() -> None:
    app = _app_with_article_service(ReadingPublishedArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/published-articles/3")

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "id": 3,
        "title": "Hello",
        "content": "World",
        "status": "published",
        "author_id": 7,
        "author_username": "alice",
        "created_at": "2026-09-14T03:00:00Z",
        "updated_at": "2026-09-14T05:00:00Z",
    }
    assert "email" not in body
    assert "author_email" not in body


async def test_unpublished_article_is_not_found_for_readers() -> None:
    app = _app_with_article_service(MissingArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/published-articles/3")

    assert response.status_code == 404
    assert response.json() == {"detail": "article 3 not found"}


async def test_reader_can_page_through_published_articles_without_an_access_token() -> None:
    app = _app_with_article_service(ListingPublishedArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/published-articles?offset=5&limit=10")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 21
    assert body["offset"] == 5
    assert body["limit"] == 10
    assert body["items"][0]["id"] == 6
    assert body["items"][0]["status"] == "published"
    assert body["items"][0]["content"] == "World"
    assert body["items"][0]["author_username"] == "alice"
    assert "email" not in body["items"][0]


async def test_published_article_list_uses_defaults_and_rejects_an_excessive_limit() -> None:
    app = _app_with_article_service(ListingPublishedArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        default_response = await client.get("/api/v1/published-articles")
        invalid_response = await client.get("/api/v1/published-articles?limit=101")

    assert default_response.status_code == 200
    assert default_response.json()["offset"] == 0
    assert default_response.json()["limit"] == 20
    assert invalid_response.status_code == 422
