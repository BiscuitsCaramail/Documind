import logging

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import create_access_token
from app.database import get_db
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services import auth_service, rate_limit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE_PATH = "/api/v1/auth"


def _set_refresh_cookie(response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=raw_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86_400,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        path=REFRESH_COOKIE_PATH,
        domain=settings.COOKIE_DOMAIN or None,
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        domain=settings.COOKIE_DOMAIN or None,
    )


def _build_token_response(user: User, raw_refresh_token: str, response: Response) -> TokenResponse:
    _set_refresh_cookie(response, raw_refresh_token)
    access_token, expires_in = create_access_token(user.id)
    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> User:
    user = auth_service.register_user(
        db,
        name=payload.name,
        email=payload.email,
        password=payload.password,
    )
    logger.info("user_registered", extra={"extra_fields": {"user_id": str(user.id)}})
    return user


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    rate_limit.enforce_rate_limit(
        request,
        bucket="login",
        limit=settings.RATE_LIMIT_LOGIN_PER_MINUTE,
    )

    user = auth_service.authenticate_user(db, email=payload.email, password=payload.password)
    raw_refresh_token = auth_service.issue_refresh_token(db, user)

    logger.info("user_logged_in", extra={"extra_fields": {"user_id": str(user.id)}})
    return _build_token_response(user, raw_refresh_token, response)


@router.post("/refresh", response_model=TokenResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)) -> TokenResponse:
    rate_limit.enforce_rate_limit(
        request,
        bucket="refresh",
        limit=settings.RATE_LIMIT_REFRESH_PER_MINUTE,
    )

    raw_refresh_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if not raw_refresh_token:
        raise AppError("MISSING_REFRESH_TOKEN", "Refresh token is missing", 401)

    user, new_refresh_token = auth_service.rotate_refresh_token(db, raw_refresh_token)
    logger.info("token_refreshed", extra={"extra_fields": {"user_id": str(user.id)}})
    return _build_token_response(user, new_refresh_token, response)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    raw_refresh_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if raw_refresh_token:
        auth_service.revoke_refresh_token(db, raw_refresh_token)

    _clear_refresh_cookie(response)
    logger.info("user_logged_out")
