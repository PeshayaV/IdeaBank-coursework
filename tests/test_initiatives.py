from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.database import engine
from app.main import app


client = TestClient(app)


@pytest.fixture
def employee():
    """Создаёт уникального тестового сотрудника и удаляет его после теста."""
    email = f"pytest-{uuid4().hex}@example.com"
    response = client.post(
        "/users",
        json={"full_name": "Тестовый сотрудник", "email": email},
    )
    assert response.status_code == 201, response.text

    user = response.json()
    yield user

    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM app_user WHERE user_id = :user_id"),
            {"user_id": user["user_id"]},
        )


@pytest.fixture(scope="session")
def moderator_id():
    """Находит тестового модератора, созданного командой app.seed."""
    with engine.connect() as connection:
        moderator_id = connection.execute(
            text(
                """
                SELECT u.user_id
                FROM app_user AS u
                JOIN "role" AS r ON r.role_id = u.role_id
                WHERE r.name = :role_name
                ORDER BY u.user_id
                LIMIT 1
                """
            ),
            {"role_name": "Модератор"},
        ).scalar_one_or_none()

    assert moderator_id is not None, (
        "Тестовый модератор не найден. Сначала запусти "
        ".\\.venv\\Scripts\\python.exe -m app.seed"
    )
    return moderator_id


@pytest.fixture
def initiative(employee):
    """Создаёт отдельную инициативу для теста и удаляет связанные записи."""
    response = client.post(
        "/initiatives",
        json={
            "title": f"pytest initiative {uuid4().hex[:8]}",
            "description": "Тестовая инициатива для проверки бизнес-правил.",
            "initiative_type": "DISCUSSION",
            "author_id": employee["user_id"],
        },
    )
    assert response.status_code == 201, response.text

    test_initiative = response.json()
    yield test_initiative

    initiative_id = test_initiative["initiative_id"]
    with engine.begin() as connection:
        # Сначала удаляем зависимые записи, затем саму инициативу.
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


def test_moderator_can_change_status_and_history_is_saved(
    employee,
    initiative,
    moderator_id,
):
    assert initiative["current_status"] == "рассматривается"

    response = client.patch(
        f"/initiatives/{initiative['initiative_id']}/status",
        json={"status": "сделано", "changed_by_user_id": moderator_id},
    )

    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["initiative_id"] == initiative["initiative_id"]
    assert updated["author_id"] == employee["user_id"]
    assert updated["current_status"] == "сделано"

    history_response = client.get(
        f"/initiatives/{initiative['initiative_id']}/history"
    )
    assert history_response.status_code == 200, history_response.text

    history = history_response.json()
    assert len(history) == 1
    assert history[0]["change_kind"] == "STATUS"
    assert history[0]["old_value"] == "рассматривается"
    assert history[0]["new_value"] == "сделано"
    assert history[0]["changed_by_user_id"] == moderator_id


def test_employee_cannot_change_status_or_add_history(
    employee,
    initiative,
):
    response = client.patch(
        f"/initiatives/{initiative['initiative_id']}/status",
        json={"status": "отклонено", "changed_by_user_id": employee["user_id"]},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Изменять статус может только модератор."

    list_response = client.get("/initiatives")
    assert list_response.status_code == 200, list_response.text
    updated = next(
        item
        for item in list_response.json()
        if item["initiative_id"] == initiative["initiative_id"]
    )
    assert updated["current_status"] == "рассматривается"

    history_response = client.get(
        f"/initiatives/{initiative['initiative_id']}/history"
    )
    assert history_response.status_code == 200, history_response.text
    assert history_response.json() == []


def test_type_change_preserves_author_and_status_and_is_saved_to_history(
    employee,
    initiative,
):
    response = client.patch(
        f"/initiatives/{initiative['initiative_id']}/type",
        json={
            "initiative_type": "PROPOSAL",
            "changed_by_user_id": employee["user_id"],
            "expected_result": "Проверить сохранение результата в тесте.",
        },
    )

    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["initiative_id"] == initiative["initiative_id"]
    assert updated["initiative_type"] == "PROPOSAL"
    assert updated["expected_result"] == "Проверить сохранение результата в тесте."
    assert updated["author_id"] == employee["user_id"]
    assert updated["current_status"] == "рассматривается"

    history_response = client.get(
        f"/initiatives/{initiative['initiative_id']}/history"
    )
    assert history_response.status_code == 200, history_response.text

    history = history_response.json()
    assert len(history) == 1
    assert history[0]["change_kind"] == "TYPE"
    assert history[0]["old_value"] == "DISCUSSION"
    assert history[0]["new_value"] == "PROPOSAL"
    assert history[0]["changed_by_user_id"] == employee["user_id"]
