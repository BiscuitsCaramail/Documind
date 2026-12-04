from app.main import app
from app.services import health_service
from fastapi.testclient import TestClient

client = TestClient(app)


def test_liveness_returns_ok() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == "0.1.0"
    assert response.headers["X-Request-ID"]


def test_readiness_ok_when_all_dependencies_respond(monkeypatch) -> None:
    monkeypatch.setattr(health_service, "check_database", lambda: None)
    monkeypatch.setattr(health_service, "check_redis", lambda: None)
    monkeypatch.setattr(health_service, "check_storage", lambda: None)

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert set(body["services"]) == {"database", "redis", "storage"}
    assert all(item["status"] == "ok" for item in body["services"].values())


def test_readiness_degrades_when_database_is_down(monkeypatch) -> None:
    def fail() -> None:
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(health_service, "check_database", fail)
    monkeypatch.setattr(health_service, "check_redis", lambda: None)
    monkeypatch.setattr(health_service, "check_storage", lambda: None)

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["services"]["database"]["status"] == "error"
    assert body["services"]["redis"]["status"] == "ok"


def test_unknown_route_uses_error_envelope() -> None:
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
