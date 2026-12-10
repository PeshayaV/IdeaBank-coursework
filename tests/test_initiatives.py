def test_moderator_can_change_status_and_history_is_saved(initiative_context):
    initiative = initiative_context["initiative"]
    employee = initiative_context["employee"]
    moderator = initiative_context["moderator"]

    assert initiative["current_status"] == "рассматривается"

    response = moderator["client"].patch(
        f"/initiatives/{initiative['initiative_id']}/status",
        json={
            "status": "сделано",
            # Чужой ID в теле не должен влиять на автора изменения.
            "changed_by_user_id": employee["user"]["user_id"],
        },
    )

    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["initiative_id"] == initiative["initiative_id"]
    assert updated["author_id"] == employee["user"]["user_id"]
    assert updated["current_status"] == "сделано"

    history_response = employee["client"].get(
        f"/initiatives/{initiative['initiative_id']}/history"
    )
    assert history_response.status_code == 200, history_response.text

    history = history_response.json()
    assert len(history) == 1
    assert history[0]["change_kind"] == "STATUS"
    assert history[0]["old_value"] == "рассматривается"
    assert history[0]["new_value"] == "сделано"
    assert history[0]["changed_by_user_id"] == moderator["user_id"]


def test_employee_cannot_change_status_even_if_they_forge_moderator_id(
    initiative_context,
):
    initiative = initiative_context["initiative"]
    employee = initiative_context["employee"]
    moderator = initiative_context["moderator"]

    response = employee["client"].patch(
        f"/initiatives/{initiative['initiative_id']}/status",
        json={
            "status": "отклонено",
            "changed_by_user_id": moderator["user_id"],
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Это действие доступно только модератору."

    list_response = employee["client"].get("/initiatives")
    assert list_response.status_code == 200, list_response.text
    updated = next(
        item
        for item in list_response.json()
        if item["initiative_id"] == initiative["initiative_id"]
    )
    assert updated["current_status"] == "рассматривается"

    history_response = employee["client"].get(
        f"/initiatives/{initiative['initiative_id']}/history"
    )
    assert history_response.status_code == 200, history_response.text
    assert history_response.json() == []


def test_type_change_preserves_author_status_and_uses_authenticated_actor(
    initiative_context,
):
    initiative = initiative_context["initiative"]
    employee = initiative_context["employee"]
    moderator = initiative_context["moderator"]

    response = employee["client"].patch(
        f"/initiatives/{initiative['initiative_id']}/type",
        json={
            "initiative_type": "PROPOSAL",
            "expected_result": "Проверить сохранение результата в тесте.",
            "changed_by_user_id": moderator["user_id"],
        },
    )

    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["initiative_id"] == initiative["initiative_id"]
    assert updated["initiative_type"] == "PROPOSAL"
    assert updated["expected_result"] == "Проверить сохранение результата в тесте."
    assert updated["author_id"] == employee["user"]["user_id"]
    assert updated["current_status"] == "рассматривается"

    history_response = employee["client"].get(
        f"/initiatives/{initiative['initiative_id']}/history"
    )
    assert history_response.status_code == 200, history_response.text

    history = history_response.json()
    assert len(history) == 1
    assert history[0]["change_kind"] == "TYPE"
    assert history[0]["old_value"] == "DISCUSSION"
    assert history[0]["new_value"] == "PROPOSAL"
    assert history[0]["changed_by_user_id"] == employee["user"]["user_id"]