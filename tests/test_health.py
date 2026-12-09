from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_health():
    response = client.get("/health/db")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_list_roles():
    response = client.get("/roles")

    assert response.status_code == 200
    role_names = [role["name"] for role in response.json()]
    assert role_names == ["Сотрудник", "Модератор"]