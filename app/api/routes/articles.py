from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query, status

from app.schemas.article import ArticleCreate, ArticlePage, ArticleResponse, ArticleUpdate
from app.schemas.auth import CurrentAccount
from app.services.article import ArticleService

router = APIRouter(
    prefix="/api/v1/articles",
    tags=["articles"],
    route_class=DishkaRoute,
)


@router.post("", response_model=ArticleResponse, status_code=status.HTTP_201_CREATED)
async def create_article(
    article_data: ArticleCreate,
    account: FromDishka[CurrentAccount],
    service: FromDishka[ArticleService],
) -> ArticleResponse:
    article = await service.create_article(account.id, article_data)
    return ArticleResponse.model_validate(article)


@router.get("", response_model=ArticlePage)
async def list_articles(
    account: FromDishka[CurrentAccount],
    service: FromDishka[ArticleService],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ArticlePage:
    articles, total = await service.list_articles(account.id, offset=offset, limit=limit)
    return ArticlePage(
        items=[ArticleResponse.model_validate(article) for article in articles],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/{article_id}", response_model=ArticleResponse)
async def get_article(
    article_id: int,
    account: FromDishka[CurrentAccount],
    service: FromDishka[ArticleService],
) -> ArticleResponse:
    article = await service.get_article(article_id, account.id)
    return ArticleResponse.model_validate(article)


@router.patch("/{article_id}", response_model=ArticleResponse)
async def update_article(
    article_id: int,
    article_data: ArticleUpdate,
    account: FromDishka[CurrentAccount],
    service: FromDishka[ArticleService],
) -> ArticleResponse:
    article = await service.update_article(article_id, account.id, article_data)
    return ArticleResponse.model_validate(article)


@router.post("/{article_id}/publish", response_model=ArticleResponse)
async def publish_article(
    article_id: int,
    account: FromDishka[CurrentAccount],
    service: FromDishka[ArticleService],
) -> ArticleResponse:
    article = await service.publish_article(article_id, account.id)
    return ArticleResponse.model_validate(article)


@router.post("/{article_id}/hide", response_model=ArticleResponse)
async def hide_article(
    article_id: int,
    account: FromDishka[CurrentAccount],
    service: FromDishka[ArticleService],
) -> ArticleResponse:
    article = await service.hide_article(article_id, account.id)
    return ArticleResponse.model_validate(article)
