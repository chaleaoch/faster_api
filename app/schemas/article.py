from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=128),
]

Content = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=65535),
]


class ArticleStatus(StrEnum):
    UNPUBLISHED = "unpublished"
    PUBLISHED = "published"
    HIDDEN = "hidden"


class ArticleCreate(BaseModel):
    title: Title
    content: Content


class ArticleUpdate(BaseModel):
    title: Title | None = None
    content: Content | None = None

    @model_validator(mode="after")
    def reject_explicit_nulls(self) -> "ArticleUpdate":
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class ArticleDO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    status: ArticleStatus
    author_id: int
    author_username: str
    created_at: datetime
    updated_at: datetime


ArticleResponse = ArticleDO


class ArticlePage(BaseModel):
    items: list[ArticleResponse]
    total: int
    offset: int
    limit: int
