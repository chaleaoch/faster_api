from app.repositories.dao.making_article import MakingArticleDao
from app.schemas.article import ArticleCreate, ArticleDO, ArticleUpdate


class MakingArticleRepository:
    def __init__(self, dao: MakingArticleDao) -> None:
        self._dao = dao

    async def get_for_author(self, article_id: int, author_id: int) -> ArticleDO | None:
        return await self._dao.get_for_author(article_id, author_id)

    async def list_for_author(
        self,
        author_id: int,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[ArticleDO], int]:
        return await self._dao.list_for_author(author_id, offset=offset, limit=limit)

    async def add(self, author_id: int, article_data: ArticleCreate) -> ArticleDO:
        return await self._dao.add(author_id, article_data)

    async def save(
        self,
        article_id: int,
        author_id: int,
        article_data: ArticleUpdate,
    ) -> ArticleDO | None:
        return await self._dao.save(article_id, author_id, article_data)
