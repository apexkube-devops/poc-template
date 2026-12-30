from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app

client = TestClient(app)


def test_healthz() -> None:
    res = client.get("/healthz")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_version_uses_settings() -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(app_name="demo", app_version="abc123")
    try:
        res = client.get("/version")
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 200
    assert res.json()["app"] == "demo"
    assert res.json()["version"] == "abc123"


def test_hello() -> None:
    res = client.get("/api/hello", params={"name": "Kevin"})
    assert res.json() == {"message": "Hello, Kevin!"}


def test_index_serves_page() -> None:
    res = client.get("/")
    assert res.status_code == 200
    assert "<form" in res.text
    assert client.get("/static/app.js").status_code == 200
