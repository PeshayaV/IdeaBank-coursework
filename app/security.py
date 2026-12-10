import hashlib
import hmac
import secrets
from typing import Any

from fastapi import Cookie, Depends, HTTPException
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_session
from app.models import AppUser


AUTH_COOKIE_NAME = "ideabank_session"
_PASSWORD_HASH_ITERATIONS = 600_000
_SESSION_SERIALIZER = URLSafeTimedSerializer(
    secret_key=settings.auth_secret_key.get_secret_value(),
    salt="ideabank-session-v1",
)


def hash_password(password: str) -> str:
    """Хеширует пароль PBKDF2-HMAC-SHA256 с индивидуальной случайной солью."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _PASSWORD_HASH_ITERATIONS,
    )
    return (
        f"pbkdf2_sha256${_PASSWORD_HASH_ITERATIONS}"
        f"${salt.hex()}${digest.hex()}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    """Сверяет пароль с сохранённым хешем, не раскрывая исходный пароль."""
    try:
        algorithm, iterations_text, salt_text, digest_text = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False

        iterations = int(iterations_text)
        if not 100_000 <= iterations <= 2_000_000:
            return False

        salt = bytes.fromhex(salt_text)
        expected_digest = bytes.fromhex(digest_text)
    except (ValueError, TypeError):
        return False

    actual_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual_digest, expected_digest)


def create_session_token(user_id: int) -> str:
    return _SESSION_SERIALIZER.dumps({"user_id": user_id})


def get_current_user(
    session_token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME),
    session: Session = Depends(get_session),
) -> AppUser:
    if session_token is None:
        raise HTTPException(status_code=401, detail="Сначала войдите в аккаунт.")

    try:
        payload: Any = _SESSION_SERIALIZER.loads(
            session_token,
            max_age=settings.auth_session_max_age_seconds,
        )
        user_id = int(payload["user_id"])
    except (BadSignature, KeyError, TypeError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Сессия недействительна или истекла. Войдите снова.",
        ) from None

    user = session.get(AppUser, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Пользователь не найден.")

    return user


def require_moderator(
    current_user: AppUser = Depends(get_current_user),
) -> AppUser:
    if current_user.role.name != "Модератор":
        raise HTTPException(
            status_code=403,
            detail="Это действие доступно только модератору.",
        )
    return current_user