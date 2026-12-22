from fastapi.testclient import TestClient
from api import app


def test_health_route_remains_available():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_react_api_health_alias_is_available():
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
