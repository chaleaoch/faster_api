from app.exceptions import ArticleNotFoundError
from app.repositories.making_article import MakingArticleRepository
from app.repositories.online_article import OnlineArticleRepository
from app.schemas.article import ArticleCreate, ArticleDO, ArticleUpdate


class ArticleService:
    def __init__(
        self,
        repository: MakingArticleRepository,
        online_repository: OnlineArticleRepository,
    ) -> None:
        self._repository = repository
        self._online_repository = online_repository

    async def create_article(self, author_id: int, article_data: ArticleCreate) -> ArticleDO:
        return await self._repository.add(author_id, article_data)

    async def list_articles(
        self,
        author_id: int,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[ArticleDO], int]:
        return await self._repository.list_for_author(author_id, offset=offset, limit=limit)

    async def get_article(self, article_id: int, author_id: int) -> ArticleDO:
        article = await self._repository.get_for_author(article_id, author_id)
        if article is None:
            raise ArticleNotFoundError(article_id)
        return article

    async def update_article(
        self,
        article_id: int,
        author_id: int,
        article_data: ArticleUpdate,
    ) -> ArticleDO:
        article = await self._repository.save(article_id, author_id, article_data)
        if article is None:
            raise ArticleNotFoundError(article_id)
        return article

    async def publish_article(self, article_id: int, author_id: int) -> ArticleDO:
        article = await self._repository.publish(article_id, author_id)
        if article is None:
            raise ArticleNotFoundError(article_id)
        return article

    async def hide_article(self, article_id: int, author_id: int) -> ArticleDO:
        article = await self._repository.hide(article_id, author_id)
        if article is None:
            raise ArticleNotFoundError(article_id)
        return article

    async def list_published_articles(
        self,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[ArticleDO], int]:
        return await self._online_repository.list(offset=offset, limit=limit)

    async def get_published_article(self, article_id: int) -> ArticleDO:
        article = await self._online_repository.get_by_id(article_id)
        if article is None:
            raise ArticleNotFoundError(article_id)
        return article
