class ArticleNotFoundError(Exception):
    def __init__(self, article_id: int) -> None:
        self.article_id = article_id
        super().__init__(f"article {article_id} not found")


class CommentNotFoundError(Exception):
    def __init__(self, comment_id: int) -> None:
        self.comment_id = comment_id
        super().__init__(f"comment {comment_id} not found")


class UserNotFoundError(Exception):
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id
        super().__init__(f"user account {user_id} not found")


class UserConflictError(Exception):
    def __init__(self, field: str | None = None) -> None:
        self.field = field
        detail = f"user account {field} already exists" if field else "user account already exists"
        super().__init__(detail)


class InvalidCredentialsError(Exception):
    def __init__(self) -> None:
        super().__init__("invalid credentials")


class InactiveAccountError(Exception):
    def __init__(self) -> None:
        super().__init__("user account is inactive")
