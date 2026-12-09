from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.database import engine
from app.main import app


client = TestClient(app)


@pytest.fixture
def employee():
    email = f"pytest-message-{uuid4().hex}@example.com"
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


@pytest.fixture
def initiative(employee):
    response = client.post(
        "/initiatives",
        json={
            "title": f"pytest messages {uuid4().hex[:8]}",
            "description": "Инициатива для проверки переписки.",
            "initiative_type": "DISCUSSION",
            "author_id": employee["user_id"],
        },
    )
    assert response.status_code == 201, response.text

    test_initiative = response.json()
    yield test_initiative

    initiative_id = test_initiative["initiative_id"]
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


def test_messages_can_be_created_and_listed_in_order(employee, initiative):
    initiative_id = initiative["initiative_id"]
    first_text = "Предлагаю обсудить эту инициативу."
    second_text = "Хорошая идея, добавлю комментарий."

    first_response = client.post(
        f"/initiatives/{initiative_id}/messages",
        json={"text": first_text, "sender_id": employee["user_id"]},
    )
    assert first_response.status_code == 201, first_response.text
    first_message = first_response.json()
    assert first_message["text"] == first_text
    assert first_message["initiative_id"] == initiative_id
    assert first_message["sender_id"] == employee["user_id"]
    assert first_message["sent_at"]

    second_response = client.post(
        f"/initiatives/{initiative_id}/messages",
        json={"text": second_text, "sender_id": employee["user_id"]},
    )
    assert second_response.status_code == 201, second_response.text
    second_message = second_response.json()

    list_response = client.get(f"/initiatives/{initiative_id}/messages")
    assert list_response.status_code == 200, list_response.text

    messages = list_response.json()
    assert [message["text"] for message in messages] == [first_text, second_text]
    assert [message["message_id"] for message in messages] == [
        first_message["message_id"],
        second_message["message_id"],
    ]


def test_blank_message_is_rejected(employee, initiative):
    response = client.post(
        f"/initiatives/{initiative['initiative_id']}/messages",
        json={"text": "   ", "sender_id": employee["user_id"]},
    )

    assert response.status_code == 422

    list_response = client.get(
        f"/initiatives/{initiative['initiative_id']}/messages"
    )
    assert list_response.status_code == 200, list_response.text
    assert list_response.json() == []


def test_message_requires_an_existing_sender(initiative):
    response = client.post(
        f"/initiatives/{initiative['initiative_id']}/messages",
        json={"text": "Сообщение от неизвестного пользователя.", "sender_id": 999_999_999},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Автор сообщения не найден."
