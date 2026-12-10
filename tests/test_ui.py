from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_home_page_serves_ideabank_interface():
    response = client.get("/")

    assert response.status_code == 200
    assert "IdeaBank" in response.text
    assert "Войдите в IdeaBank" in response.text


def test_ui_static_assets_are_served():
    css_response = client.get("/static/styles.css")
    js_response = client.get("/static/app.js")

    assert css_response.status_code == 200
    assert "--forest" in css_response.text
    assert js_response.status_code == 200
    assert "credentials: \"same-origin\"" in js_response.text
