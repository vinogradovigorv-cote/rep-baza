from fastapi.testclient import TestClient

from backend.app.main import app


def test_liveness_endpoint_returns_ok():
    client = TestClient(app)

    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
