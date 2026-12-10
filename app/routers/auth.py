from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_session
from app.models import AppUser, Role
from app.schemas import AuthUserRead, LoginRequest, RegisterRequest
from app.security import (
    AUTH_COOKIE_NAME,
    create_session_token,
    get_current_user,
    hash_password,
    verify_password,
)


router = APIRouter(prefix="/auth", tags=["authentication"])


def _auth_user_read(user: AppUser) -> AuthUserRead:
    return AuthUserRead(
        user_id=user.user_id,
        full_name=user.full_name,
        email=user.email,
        role_name=user.role.name,
    )


def _set_session_cookie(response: Response, user_id: int) -> None:
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=create_session_token(user_id),
        max_age=settings.auth_session_max_age_seconds,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        path="/",
    )


@router.post("/register", response_model=AuthUserRead, status_code=201)
def register(
    data: RegisterRequest,
    response: Response,
    session: Session = Depends(get_session),
) -> AuthUserRead:
    employee_role = session.scalar(
        select(Role).where(Role.name == "Сотрудник")
    )
    if employee_role is None:
        raise HTTPException(
            status_code=500,
            detail="Роль «Сотрудник» не найдена. Запусти app.seed.",
        )

    email = str(data.email).lower()
    existing_user = session.scalar(
        select(AppUser).where(func.lower(AppUser.email) == email)
    )
    if existing_user is not None:
        raise HTTPException(status_code=409, detail="Этот email уже зарегистрирован.")

    user = AppUser(
        full_name=data.full_name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role_id=employee_role.role_id,
    )
    session.add(user)

    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Не удалось создать аккаунт. Проверь email.",
        ) from error

    session.refresh(user)
    _set_session_cookie(response, user.user_id)
    return _auth_user_read(user)


@router.post("/login", response_model=AuthUserRead)
def login(
    data: LoginRequest,
    response: Response,
    session: Session = Depends(get_session),
) -> AuthUserRead:
    email = str(data.email).lower()
    user = session.scalar(
        select(AppUser).where(func.lower(AppUser.email) == email)
    )

    if (
        user is None
        or user.password_hash is None
        or not verify_password(data.password, user.password_hash)
    ):
        raise HTTPException(status_code=401, detail="Неверный email или пароль.")

    _set_session_cookie(response, user.user_id)
    return _auth_user_read(user)


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
    )


@router.get("/me", response_model=AuthUserRead)
def get_me(current_user: AppUser = Depends(get_current_user)) -> AuthUserRead:
    return _auth_user_read(current_user)