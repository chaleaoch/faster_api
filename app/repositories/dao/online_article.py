from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.online_article import OnlineArticle
from app.models.user import User
from app.schemas.article import ArticleDO, ArticleStatus


class OnlineArticleDao:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_published(self, article_id: int) -> ArticleDO | None:
        article = await self._session.get(OnlineArticle, article_id)
        if article is None or article.status != ArticleStatus.PUBLISHED.value:
            return None
        return await self._to_do(article)

    async def list_published(
        self,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[ArticleDO], int]:
        articles = await self._session.scalars(
            select(OnlineArticle)
            .where(OnlineArticle.status == ArticleStatus.PUBLISHED.value)
            .order_by(OnlineArticle.id)
            .offset(offset)
            .limit(limit),
        )
        total_result = await self._session.execute(
            select(func.count(OnlineArticle.id)).where(
                OnlineArticle.status == ArticleStatus.PUBLISHED.value,
            ),
        )
        items = [await self._to_do(article) for article in articles.all()]
        return items, int(total_result.scalar_one())

    async def _to_do(self, article: OnlineArticle) -> ArticleDO:
        author = await self._session.get(User, article.author_id)
        username = author.username if author is not None else ""
        return ArticleDO(
            id=article.id,
            title=article.title,
            content=article.content,
            status=ArticleStatus(article.status),
            author_id=article.author_id,
            author_username=username,
            created_at=article.created_at,
            updated_at=article.updated_at,
        )
