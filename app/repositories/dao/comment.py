from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comment import Comment
from app.models.online_article import OnlineArticle
from app.models.user import User
from app.schemas.article import ArticleStatus
from app.schemas.comment import CommentCreate, CommentDO


class CommentDao:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(
        self,
        article_id: int,
        commenter_id: int,
        comment_data: CommentCreate,
    ) -> CommentDO | None:
        try:
            article = await self._session.get(OnlineArticle, article_id)
            if article is None or article.status != ArticleStatus.PUBLISHED.value:
                return None
            comment = Comment(
                article_id=article_id,
                commenter_id=commenter_id,
                content=comment_data.content,
            )
            self._session.add(comment)
            await self._session.flush()
            await self._session.refresh(comment)
            comment_do = await self._to_do(comment)
            await self._session.commit()
            return comment_do
        except Exception:
            await self._session.rollback()
            raise

    async def list_for_published(
        self,
        article_id: int,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[CommentDO], int] | None:
        article = await self._session.get(OnlineArticle, article_id)
        if article is None or article.status != ArticleStatus.PUBLISHED.value:
            return None
        comments = await self._session.scalars(
            select(Comment)
            .where(Comment.article_id == article_id)
            .order_by(Comment.id)
            .offset(offset)
            .limit(limit),
        )
        total_result = await self._session.execute(
            select(func.count(Comment.id)).where(Comment.article_id == article_id),
        )
        items = [await self._to_do(comment) for comment in comments.all()]
        return items, int(total_result.scalar_one())

    async def delete_for_commenter(
        self,
        article_id: int,
        comment_id: int,
        commenter_id: int,
    ) -> bool:
        try:
            comment = await self._session.get(Comment, comment_id)
            if (
                comment is None
                or comment.article_id != article_id
                or comment.commenter_id != commenter_id
            ):
                return False
            await self._session.delete(comment)
            await self._session.commit()
            return True
        except Exception:
            await self._session.rollback()
            raise

    async def _to_do(self, comment: Comment) -> CommentDO:
        commenter = await self._session.get(User, comment.commenter_id)
        username = commenter.username if commenter is not None else ""
        return CommentDO(
            id=comment.id,
            article_id=comment.article_id,
            commenter_id=comment.commenter_id,
            commenter_username=username,
            content=comment.content,
            created_at=comment.created_at,
        )
