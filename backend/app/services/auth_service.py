from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models import RefreshToken, User


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == normalize_email(email)))


def register_user(db: Session, *, name: str, email: str, password: str) -> User:
    if not settings.ALLOW_PUBLIC_SIGNUP:
        raise AppError("SIGNUP_DISABLED", "Public signup is disabled", 403)

    email = normalize_email(email)
    if get_user_by_email(db, email) is not None:
        raise AppError(
            "EMAIL_ALREADY_REGISTERED",
            "An account with this email already exists",
            409,
        )

    user = User(name=name.strip(), email=email, password_hash=hash_password(password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(
            "EMAIL_ALREADY_REGISTERED",
            "An account with this email already exists",
            409,
        ) from None

    db.refresh(user)
    return user


def authenticate_user(db: Session, *, email: str, password: str) -> User:
    user = get_user_by_email(db, email)
    password_hash = user.password_hash if user is not None else DUMMY_PASSWORD_HASH
    password_ok = verify_password(password, password_hash)

    if user is None or not password_ok:
        raise AppError("INVALID_CREDENTIALS", "Invalid email or password", 401)

    return user


def _refresh_expiry() -> datetime:
    return datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)


def issue_refresh_token(db: Session, user: User) -> str:
    raw_token = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_token),
            expires_at=_refresh_expiry(),
        )
    )
    db.commit()
    return raw_token


def revoke_refresh_token(db: Session, raw_token: str) -> None:
    token = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw_token))
    )
    if token is None or token.revoked_at is not None:
        return

    token.revoked_at = datetime.now(UTC)
    db.commit()


def revoke_token_family(db: Session, user_id) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    db.commit()


def rotate_refresh_token(db: Session, raw_token: str) -> tuple[User, str]:
    token = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw_token))
    )
    now = datetime.now(UTC)

    if token is None:
        raise AppError("INVALID_REFRESH_TOKEN", "Refresh token is invalid", 401)

    if token.revoked_at is not None:
        revoke_token_family(db, token.user_id)
        raise AppError(
            "REFRESH_TOKEN_REUSED",
            "Refresh token reuse detected; all sessions have been revoked",
            401,
        )

    if token.expires_at <= now:
        token.revoked_at = now
        db.commit()
        raise AppError("INVALID_REFRESH_TOKEN", "Refresh token is invalid", 401)

    user = db.get(User, token.user_id)
    if user is None:
        raise AppError("INVALID_REFRESH_TOKEN", "Refresh token is invalid", 401)

    new_raw_token = generate_refresh_token()
    new_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(new_raw_token),
        expires_at=_refresh_expiry(),
    )
    db.add(new_token)
    db.flush()

    token.revoked_at = now
    token.replaced_by = new_token.id
    db.commit()

    return user, new_raw_token
