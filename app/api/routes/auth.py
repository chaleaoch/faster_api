from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Response, status

from app.schemas.auth import LoginRequest, RefreshRequest, TokenPair
from app.services.auth import AuthService

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["auth"],
    route_class=DishkaRoute,
)


@router.post("/login", response_model=TokenPair)
async def login(
    credentials: LoginRequest,
    service: FromDishka[AuthService],
) -> TokenPair:
    return await service.login(credentials)


@router.post("/refresh", response_model=TokenPair)
async def refresh(
    request: RefreshRequest,
    service: FromDishka[AuthService],
) -> TokenPair:
    return await service.refresh(request)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: RefreshRequest,
    service: FromDishka[AuthService],
) -> Response:
    await service.logout(request)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
