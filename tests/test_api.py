import builtins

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


def test_health_does_not_import_heavy_investigation_pipeline(monkeypatch):
    original_import = builtins.__import__

    def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "datasleuth.pipeline":
            raise AssertionError("Health endpoint must not import the investigation pipeline")
        return original_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    response = TestClient(app).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
