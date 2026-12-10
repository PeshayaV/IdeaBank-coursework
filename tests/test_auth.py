from fastapi.testclient import TestClient

from app.main import app


def test_registration_creates_employee_and_starts_session(employee_account):
    user = employee_account["user"]
    client = employee_account["client"]

    assert user["role_name"] == "Сотрудник"
    assert "password_hash" not in user

    response = client.get("/auth/me")
    assert response.status_code == 200, response.text
    assert response.json()["user_id"] == user["user_id"]
    assert response.json()["role_name"] == "Сотрудник"


def test_login_accepts_valid_credentials(employee_account):
    with TestClient(app) as client:
        response = client.post(
            "/auth/login",
            json={
                "email": employee_account["email"],
                "password": employee_account["password"],
            },
        )
        assert response.status_code == 200, response.text

        me_response = client.get("/auth/me")
        assert me_response.status_code == 200, me_response.text
        assert me_response.json()["email"] == employee_account["email"]


def test_login_rejects_wrong_password(employee_account):
    with TestClient(app) as client:
        response = client.post(
            "/auth/login",
            json={
                "email": employee_account["email"],
                "password": "not-the-correct-password",
            },
        )

    assert response.status_code == 401
    assert response.json()["detail"] == "Неверный email или пароль."


def test_protected_initiatives_require_login():
    with TestClient(app) as client:
        response = client.get("/initiatives")

    assert response.status_code == 401


def test_logout_clears_session(employee_account):
    client = employee_account["client"]

    logout_response = client.post("/auth/logout")
    assert logout_response.status_code == 204

    me_response = client.get("/auth/me")
    assert me_response.status_code == 401