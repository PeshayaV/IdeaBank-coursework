from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database import engine
from app.main import app
from app.models import AppUser, Role
from app.security import hash_password


TEST_PASSWORD = "Test-password-2026!"


@pytest.fixture
def employee_account():
    email = f"pytest-employee-{uuid4().hex}@example.com"

    with TestClient(app) as client:
        response = client.post(
            "/auth/register",
            json={
                "full_name": "Тестовый сотрудник",
                "email": email,
                "password": TEST_PASSWORD,
                # Проверяем, что публичная регистрация игнорирует попытку
                # самостоятельно выбрать роль модератора.
                "role_id": 2,
            },
        )
        assert response.status_code == 201, response.text
        user = response.json()

        yield {
            "client": client,
            "user": user,
            "email": email,
            "password": TEST_PASSWORD,
        }

    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM app_user WHERE user_id = :user_id"),
            {"user_id": user["user_id"]},
        )


@pytest.fixture
def moderator_account():
    email = f"pytest-moderator-{uuid4().hex}@example.test"
    password = "Moderator-test-2026!"

    with Session(engine) as session:
        moderator_role = session.scalar(
            select(Role).where(Role.name == "Модератор")
        )
        assert moderator_role is not None, (
            "Роль «Модератор» не найдена. Сначала запусти app.seed."
        )

        moderator = AppUser(
            full_name="Тестовый модератор",
            email=email,
            password_hash=hash_password(password),
            role_id=moderator_role.role_id,
        )
        session.add(moderator)
        session.commit()
        session.refresh(moderator)
        moderator_id = moderator.user_id

    with TestClient(app) as client:
        response = client.post(
            "/auth/login",
            json={"email": email, "password": password},
        )
        assert response.status_code == 200, response.text
        user = response.json()

        yield {
            "client": client,
            "user": user,
            "user_id": moderator_id,
            "email": email,
            "password": password,
        }

    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM app_user WHERE user_id = :user_id"),
            {"user_id": moderator_id},
        )


@pytest.fixture
def initiative_context(employee_account, moderator_account):
    client = employee_account["client"]
    response = client.post(
        "/initiatives",
        json={
            "title": f"pytest initiative {uuid4().hex[:8]}",
            "description": "Тестовая инициатива для проверки бизнес-правил.",
            "initiative_type": "DISCUSSION",
        },
    )
    assert response.status_code == 201, response.text
    initiative = response.json()

    yield {
        "initiative": initiative,
        "employee": employee_account,
        "moderator": moderator_account,
    }

    initiative_id = initiative["initiative_id"]
    with engine.begin() as connection:
        for statement in (
            "DELETE FROM message WHERE initiative_id = :initiative_id",
            "DELETE FROM initiative_change WHERE initiative_id = :initiative_id",
            "DELETE FROM discussion WHERE initiative_id = :initiative_id",
            "DELETE FROM proposal WHERE initiative_id = :initiative_id",
            "DELETE FROM initiative WHERE initiative_id = :initiative_id",
        ):
            connection.execute(
                text(statement),
                {"initiative_id": initiative_id},
            )
