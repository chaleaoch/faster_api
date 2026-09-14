from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query

from app.schemas.article import ArticlePage, ArticleResponse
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
