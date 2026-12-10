from fastapi.testclient import TestClient

from app.main import app


def test_messages_are_created_in_order_and_sender_comes_from_session(
    initiative_context,
):
    initiative = initiative_context["initiative"]
    employee = initiative_context["employee"]
    moderator = initiative_context["moderator"]
    client = employee["client"]
    initiative_id = initiative["initiative_id"]

    first_text = "Предлагаю обсудить эту инициативу."
    second_text = "Хорошая идея, добавлю комментарий."

    first_response = client.post(
        f"/initiatives/{initiative_id}/messages",
        json={
            "text": first_text,
            # Endpoint must ignore a client-supplied sender ID.
            "sender_id": moderator["user_id"],
        },
    )
    assert first_response.status_code == 201, first_response.text
    first_message = first_response.json()
    assert first_message["text"] == first_text
    assert first_message["initiative_id"] == initiative_id
    assert first_message["sender_id"] == employee["user"]["user_id"]
    assert first_message["sent_at"]

    second_response = client.post(
        f"/initiatives/{initiative_id}/messages",
        json={"text": second_text},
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


def test_blank_message_is_rejected(initiative_context):
    initiative = initiative_context["initiative"]
    client = initiative_context["employee"]["client"]

    response = client.post(
        f"/initiatives/{initiative['initiative_id']}/messages",
        json={"text": "   "},
    )

    assert response.status_code == 422

    list_response = client.get(
        f"/initiatives/{initiative['initiative_id']}/messages"
    )
    assert list_response.status_code == 200, list_response.text
    assert list_response.json() == []


def test_message_routes_require_login():
    with TestClient(app) as client:
        response = client.get("/initiatives/1/messages")

    assert response.status_code == 401