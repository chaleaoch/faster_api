class UserNotFoundError(Exception):
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id
        super().__init__(f"user account {user_id} not found")


class UserConflictError(Exception):
    def __init__(self, field: str | None = None) -> None:
        self.field = field
        detail = f"user account {field} already exists" if field else "user account already exists"
        super().__init__(detail)
