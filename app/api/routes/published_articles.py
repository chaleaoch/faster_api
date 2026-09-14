from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query, Response, status

from app.schemas.article import ArticlePage, ArticleResponse
from app.schemas.auth import CurrentAccount
from app.schemas.comment import CommentCreate, CommentPage, CommentResponse
from app.services.article import ArticleService

router = APIRouter(
    prefix="/api/v1/published-articles",
    tags=["published-articles"],
    route_class=DishkaRoute,
)


@router.get("", response_model=ArticlePage)
async def list_published_articles(
    service: FromDishka[ArticleService],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ArticlePage:
    articles, total = await service.list_published_articles(offset=offset, limit=limit)
    return ArticlePage(
        items=[ArticleResponse.model_validate(article) for article in articles],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/{article_id}", response_model=ArticleResponse)
async def get_published_article(
    article_id: int,
    service: FromDishka[ArticleService],
) -> ArticleResponse:
    article = await service.get_published_article(article_id)
    return ArticleResponse.model_validate(article)


@router.post(
    "/{article_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_comment(
    article_id: int,
    comment_data: CommentCreate,
    account: FromDishka[CurrentAccount],
    service: FromDishka[ArticleService],
) -> CommentResponse:
    comment = await service.create_comment(article_id, account.id, comment_data)
    return CommentResponse.model_validate(comment)


@router.get("/{article_id}/comments", response_model=CommentPage)
async def list_comments(
    article_id: int,
    service: FromDishka[ArticleService],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> CommentPage:
    comments, total = await service.list_comments(article_id, offset=offset, limit=limit)
    return CommentPage(
        items=[CommentResponse.model_validate(comment) for comment in comments],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.delete("/{article_id}/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    article_id: int,
    comment_id: int,
    account: FromDishka[CurrentAccount],
    service: FromDishka[ArticleService],
) -> Response:
    await service.delete_comment(article_id, comment_id, account.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
