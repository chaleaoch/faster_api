from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

CommentContent = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=1024),
]


class CommentCreate(BaseModel):
    content: CommentContent


class CommentDO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    article_id: int
    commenter_id: int
    commenter_username: str
    content: str
    created_at: datetime


CommentResponse = CommentDO


class CommentPage(BaseModel):
    items: list[CommentResponse]
    total: int
    offset: int
    limit: int
