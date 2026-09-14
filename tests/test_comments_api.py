from datetime import UTC, datetime, timedelta

import jwt
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.security import create_access_token
from app.exceptions import ArticleNotFoundError, CommentNotFoundError
from app.main import create_app
from app.schemas.article import ArticleResponse
from app.schemas.comment import CommentCreate, CommentResponse
from tests.overrides import ArticleServiceOverride


def _settings() -> Settings:
    return Settings(_env_file=None, create_tables_on_startup=False)


def _app_with_article_service(service: object) -> FastAPI:
    return create_app(
        _settings(),
        extra_providers=[ArticleServiceOverride(service)],
    )


def _bearer(user_id: int = 8) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user_id, _settings())}"}


def sample_comment(**overrides: object) -> CommentResponse:
    payload: dict[str, object] = {
        "id": 1,
        "article_id": 3,
        "commenter_id": 8,
        "commenter_username": "bob",
        "content": "Nice piece",
        "created_at": datetime(2026, 9, 14, 7, 0, tzinfo=UTC),
    }
    payload.update(overrides)
    return CommentResponse.model_validate(payload)


class CreatingCommentService:
    async def create_comment(
        self,
        article_id: int,
        commenter_id: int,
        comment_data: CommentCreate,
    ) -> CommentResponse:
        return sample_comment(
            article_id=article_id,
            commenter_id=commenter_id,
            content=comment_data.content,
        )


class MissingPublishedArticleService:
    async def create_comment(
        self,
        article_id: int,
        commenter_id: int,
        comment_data: CommentCreate,
    ) -> CommentResponse:
        raise ArticleNotFoundError(article_id)

    async def list_comments(
        self,
        article_id: int,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[CommentResponse], int]:
        raise ArticleNotFoundError(article_id)


class ListingCommentService:
    async def list_comments(
        self,
        article_id: int,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[CommentResponse], int]:
        return (
            [sample_comment(id=6, article_id=article_id)],
            21,
        )


async def test_commenter_can_leave_a_comment_on_a_published_article() -> None:
    app = _app_with_article_service(CreatingCommentService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/published-articles/3/comments",
            json={"content": "  Nice piece  "},
            headers=_bearer(8),
        )

    assert response.status_code == 201
    body = response.json()
    assert body == {
        "id": 1,
        "article_id": 3,
        "commenter_id": 8,
        "commenter_username": "bob",
        "content": "Nice piece",
        "created_at": "2026-09-14T07:00:00Z",
    }
    assert "email" not in body
    assert "commenter_email" not in body


async def test_creating_a_comment_without_an_access_token_is_unauthorized() -> None:
    app = _app_with_article_service(CreatingCommentService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/published-articles/3/comments",
            json={"content": "Nice piece"},
        )

    assert response.status_code == 401


async def test_invalid_or_expired_access_token_cannot_create_or_delete_a_comment() -> None:
    app = _app_with_article_service(CreatingCommentService())
    settings = _settings()
    expired = jwt.encode(
        {
            "sub": "8",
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
        invalid_create = await client.post(
            "/api/v1/published-articles/3/comments",
            json={"content": "Nice piece"},
            headers={"Authorization": "Bearer not-a-token"},
        )
        expired_create = await client.post(
            "/api/v1/published-articles/3/comments",
            json={"content": "Nice piece"},
            headers={"Authorization": f"Bearer {expired}"},
        )
        invalid_delete = await client.delete(
            "/api/v1/published-articles/3/comments/1",
            headers={"Authorization": "Bearer not-a-token"},
        )
        expired_delete = await client.delete(
            "/api/v1/published-articles/3/comments/1",
            headers={"Authorization": f"Bearer {expired}"},
        )

    assert invalid_create.status_code == 401
    assert expired_create.status_code == 401
    assert invalid_create.json() == expired_create.json()
    assert invalid_delete.status_code == 401
    assert expired_delete.status_code == 401
    assert invalid_delete.json() == expired_delete.json()


async def test_comment_content_must_be_nonempty_and_within_length_limits() -> None:
    app = _app_with_article_service(CreatingCommentService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        blank = await client.post(
            "/api/v1/published-articles/3/comments",
            json={"content": "   "},
            headers=_bearer(),
        )
        too_long = await client.post(
            "/api/v1/published-articles/3/comments",
            json={"content": "你" * 1025},
            headers=_bearer(),
        )

    assert blank.status_code == 422
    assert too_long.status_code == 422


async def test_commenting_on_an_unpublished_or_missing_article_is_not_found() -> None:
    app = _app_with_article_service(MissingPublishedArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/published-articles/3/comments",
            json={"content": "Nice piece"},
            headers=_bearer(),
        )

    assert response.status_code == 404
    assert response.json() == {"detail": "article 3 not found"}


async def test_reader_can_page_through_comments_without_an_access_token() -> None:
    app = _app_with_article_service(ListingCommentService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/published-articles/3/comments?offset=5&limit=10")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 21
    assert body["offset"] == 5
    assert body["limit"] == 10
    assert body["items"][0]["id"] == 6
    assert body["items"][0]["article_id"] == 3
    assert body["items"][0]["commenter_id"] == 8
    assert body["items"][0]["commenter_username"] == "bob"
    assert body["items"][0]["content"] == "Nice piece"
    assert "email" not in body["items"][0]


async def test_comment_list_uses_defaults_and_rejects_an_excessive_limit() -> None:
    app = _app_with_article_service(ListingCommentService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        default_response = await client.get("/api/v1/published-articles/3/comments")
        invalid_response = await client.get("/api/v1/published-articles/3/comments?limit=101")

    assert default_response.status_code == 200
    assert default_response.json()["offset"] == 0
    assert default_response.json()["limit"] == 20
    assert invalid_response.status_code == 422


async def test_listing_comments_on_an_unpublished_or_missing_article_is_not_found() -> None:
    app = _app_with_article_service(MissingPublishedArticleService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/published-articles/3/comments")

    assert response.status_code == 404
    assert response.json() == {"detail": "article 3 not found"}


class DeletingOwnCommentService:
    async def delete_comment(self, article_id: int, comment_id: int, commenter_id: int) -> None:
        return None


class MissingCommentService:
    async def delete_comment(self, article_id: int, comment_id: int, commenter_id: int) -> None:
        raise CommentNotFoundError(comment_id)


async def test_commenter_can_delete_own_comment() -> None:
    app = _app_with_article_service(DeletingOwnCommentService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.delete(
            "/api/v1/published-articles/3/comments/1",
            headers=_bearer(8),
        )

    assert response.status_code == 204
    assert response.content == b""


async def test_deleting_someone_elses_or_unknown_comment_is_not_found() -> None:
    app = _app_with_article_service(MissingCommentService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.delete(
            "/api/v1/published-articles/3/comments/1",
            headers=_bearer(7),
        )

    assert response.status_code == 404
    assert response.json() == {"detail": "comment 1 not found"}


async def test_deleting_a_comment_without_an_access_token_is_unauthorized() -> None:
    app = _app_with_article_service(DeletingOwnCommentService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.delete("/api/v1/published-articles/3/comments/1")

    assert response.status_code == 401


async def test_comments_have_no_update_or_reply_interface() -> None:
    app = _app_with_article_service(CreatingCommentService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        patch = await client.patch(
            "/api/v1/published-articles/3/comments/1",
            json={"content": "Edited"},
            headers=_bearer(),
        )
        reply = await client.post(
            "/api/v1/published-articles/3/comments/1/comments",
            json={"content": "A reply"},
            headers=_bearer(),
        )

    assert patch.status_code == 405
    assert reply.status_code == 404


class CommentsSurviveHideService:
    def __init__(self) -> None:
        self._published = True
        self._comments = [sample_comment()]

    async def hide_article(self, article_id: int, author_id: int) -> ArticleResponse:
        self._published = False
        return ArticleResponse.model_validate(
            {
                "id": article_id,
                "title": "Hello",
                "content": "World",
                "status": "hidden",
                "author_id": author_id,
                "author_username": "alice",
                "created_at": datetime(2026, 9, 14, 3, 0, tzinfo=UTC),
                "updated_at": datetime(2026, 9, 14, 6, 0, tzinfo=UTC),
            },
        )

    async def publish_article(self, article_id: int, author_id: int) -> ArticleResponse:
        self._published = True
        return ArticleResponse.model_validate(
            {
                "id": article_id,
                "title": "Hello",
                "content": "World",
                "status": "published",
                "author_id": author_id,
                "author_username": "alice",
                "created_at": datetime(2026, 9, 14, 3, 0, tzinfo=UTC),
                "updated_at": datetime(2026, 9, 14, 8, 0, tzinfo=UTC),
            },
        )

    async def list_comments(
        self,
        article_id: int,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[CommentResponse], int]:
        if not self._published:
            raise ArticleNotFoundError(article_id)
        return self._comments, len(self._comments)


async def test_comments_remain_after_hide_and_republish() -> None:
    app = _app_with_article_service(CommentsSurviveHideService())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        before = await client.get("/api/v1/published-articles/3/comments")
        hide = await client.post("/api/v1/articles/3/hide", headers=_bearer(7))
        hidden_list = await client.get("/api/v1/published-articles/3/comments")
        republish = await client.post("/api/v1/articles/3/publish", headers=_bearer(7))
        after = await client.get("/api/v1/published-articles/3/comments")

    assert before.status_code == 200
    assert before.json()["items"][0]["content"] == "Nice piece"
    assert hide.status_code == 200
    assert hidden_list.status_code == 404
    assert republish.status_code == 200
    assert after.status_code == 200
    assert after.json()["items"][0]["id"] == 1
    assert after.json()["items"][0]["content"] == "Nice piece"
