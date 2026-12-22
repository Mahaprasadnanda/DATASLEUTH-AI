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


def test_vercel_frontend_origin_is_allowed_by_cors():
    client = TestClient(app)
    response = client.options(
        "/api/health",
        headers={
            "Origin": "https://datasleuth-ai-ten.vercel.app",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://datasleuth-ai-ten.vercel.app"


def test_vercel_preview_origin_is_allowed_by_cors():
    client = TestClient(app)
    origin = "https://datasleuth-otiml1spt-mahaprasad-nandas-projects.vercel.app"
    response = client.options(
        "/health",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_vercel_preview_json_post_preflight_is_allowed():
    client = TestClient(app)
    origin = "https://datasleuth-otiml1spt-mahaprasad-nandas-projects.vercel.app"
    response = client.options(
        "/api/incidents/example/approve",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert "content-type" in response.headers["access-control-allow-headers"].lower()
