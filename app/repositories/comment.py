from app.repositories.dao.comment import CommentDao
from app.schemas.comment import CommentCreate, CommentDO


class CommentRepository:
    def __init__(self, dao: CommentDao) -> None:
        self._dao = dao

    async def add(
        self,
        article_id: int,
        commenter_id: int,
        comment_data: CommentCreate,
    ) -> CommentDO | None:
        return await self._dao.add(article_id, commenter_id, comment_data)

    async def list_for_published(
        self,
        article_id: int,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[CommentDO], int] | None:
        return await self._dao.list_for_published(article_id, offset=offset, limit=limit)

    async def delete_for_commenter(
        self,
        article_id: int,
        comment_id: int,
        commenter_id: int,
    ) -> bool:
        return await self._dao.delete_for_commenter(article_id, comment_id, commenter_id)
