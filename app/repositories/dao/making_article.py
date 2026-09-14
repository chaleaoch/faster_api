from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.making_article import MakingArticle
from app.models.online_article import OnlineArticle
from app.models.user import User
from app.schemas.article import ArticleCreate, ArticleDO, ArticleStatus, ArticleUpdate


class MakingArticleDao:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_for_author(self, article_id: int, author_id: int) -> ArticleDO | None:
        article = await self._session.get(MakingArticle, article_id)
        if article is None or article.author_id != author_id:
            return None
        return await self._to_do(article)

    async def list_for_author(
        self,
        author_id: int,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[ArticleDO], int]:
        articles = await self._session.scalars(
            select(MakingArticle)
            .where(MakingArticle.author_id == author_id)
            .order_by(MakingArticle.id)
            .offset(offset)
            .limit(limit),
        )
        total_result = await self._session.execute(
            select(func.count(MakingArticle.id)).where(MakingArticle.author_id == author_id),
        )
        author = await self._session.get(User, author_id)
        username = author.username if author is not None else ""
        return (
            [self._to_do_with_username(article, username) for article in articles.all()],
            int(total_result.scalar_one()),
        )

    async def add(self, author_id: int, article_data: ArticleCreate) -> ArticleDO:
        article = MakingArticle(
            title=article_data.title,
            content=article_data.content,
            author_id=author_id,
            status=ArticleStatus.UNPUBLISHED.value,
        )
        try:
            self._session.add(article)
            await self._session.flush()
            await self._session.refresh(article)
            article_do = await self._to_do(article)
            await self._session.commit()
            return article_do
        except Exception:
            await self._session.rollback()
            raise

    async def save(
        self,
        article_id: int,
        author_id: int,
        article_data: ArticleUpdate,
    ) -> ArticleDO | None:
        try:
            article = await self._session.get(MakingArticle, article_id)
            if article is None or article.author_id != author_id:
                return None
            if "title" in article_data.model_fields_set:
                assert article_data.title is not None
                article.title = article_data.title
            if "content" in article_data.model_fields_set:
                assert article_data.content is not None
                article.content = article_data.content
            article.status = ArticleStatus.UNPUBLISHED.value
            article.updated_at = datetime.now(UTC).replace(tzinfo=None)
            await self._session.flush()
            await self._session.refresh(article)
            article_do = await self._to_do(article)
            await self._session.commit()
            return article_do
        except Exception:
            await self._session.rollback()
            raise

    async def publish(self, article_id: int, author_id: int) -> ArticleDO | None:
        try:
            article = await self._session.get(MakingArticle, article_id)
            if article is None or article.author_id != author_id:
                return None
            now = datetime.now(UTC).replace(tzinfo=None)
            article.status = ArticleStatus.PUBLISHED.value
            article.updated_at = now
            online = await self._session.get(OnlineArticle, article_id)
            if online is None:
                self._session.add(
                    OnlineArticle(
                        id=article.id,
                        title=article.title,
                        content=article.content,
                        author_id=article.author_id,
                        status=ArticleStatus.PUBLISHED.value,
                        created_at=article.created_at,
                        updated_at=now,
                    ),
                )
            else:
                online.title = article.title
                online.content = article.content
                online.author_id = article.author_id
                online.status = ArticleStatus.PUBLISHED.value
                online.updated_at = now
            await self._session.flush()
            await self._session.refresh(article)
            article_do = await self._to_do(article)
            await self._session.commit()
            return article_do
        except Exception:
            await self._session.rollback()
            raise

    async def hide(self, article_id: int, author_id: int) -> ArticleDO | None:
        try:
            article = await self._session.get(MakingArticle, article_id)
            if article is None or article.author_id != author_id:
                return None
            now = datetime.now(UTC).replace(tzinfo=None)
            article.status = ArticleStatus.HIDDEN.value
            article.updated_at = now
            online = await self._session.get(OnlineArticle, article_id)
            if online is not None:
                online.status = ArticleStatus.HIDDEN.value
                online.updated_at = now
            await self._session.flush()
            await self._session.refresh(article)
            article_do = await self._to_do(article)
            await self._session.commit()
            return article_do
        except Exception:
            await self._session.rollback()
            raise

    async def _to_do(self, article: MakingArticle) -> ArticleDO:
        author = await self._session.get(User, article.author_id)
        username = author.username if author is not None else ""
        return self._to_do_with_username(article, username)

    def _to_do_with_username(self, article: MakingArticle, username: str) -> ArticleDO:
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
