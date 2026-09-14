from dishka import Provider, Scope, provide
from fastapi import Request

from app.core.config import Settings
from app.core.security import decode_access_token
from app.exceptions import InvalidCredentialsError
from app.schemas.auth import CurrentAccount


class CurrentAccountProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def current_account(self, request: Request, settings: Settings) -> CurrentAccount:
        authorization = request.headers.get("Authorization")
        if authorization is None:
            raise InvalidCredentialsError
        scheme, separator, token = authorization.partition(" ")
        if separator == "" or scheme.lower() != "bearer" or not token:
            raise InvalidCredentialsError
        return CurrentAccount(id=decode_access_token(token, settings))
