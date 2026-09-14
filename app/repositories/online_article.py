from app.repositories.cache.online_article import OnlineArticleCache
from app.repositories.dao.online_article import OnlineArticleDao
from app.schemas.article import ArticleDO


class OnlineArticleRepository:
    def __init__(self, dao: OnlineArticleDao, cache: OnlineArticleCache) -> None:
        self._dao = dao
        self._cache = cache

    async def get_by_id(self, article_id: int) -> ArticleDO | None:
        cached_article = await self._cache.get(article_id)
        if cached_article is not None:
            return cached_article
        article = await self._dao.get_published(article_id)
        if article is None:
            return None
        await self._cache.set(article)
        return article

    async def list(self, *, offset: int, limit: int) -> tuple[list[ArticleDO], int]:
        return await self._dao.list_published(offset=offset, limit=limit)
