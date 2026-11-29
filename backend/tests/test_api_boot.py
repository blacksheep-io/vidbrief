"""Regression tests for application boot / route registration.

The original suite exercised pipeline functions directly but never imported
the FastAPI app — so a route-registration crash (the DELETE endpoint's 204
status combined with an inferred response model made FastAPI raise
``AssertionError: Status code 204 must not have a response body`` at import
time) shipped unnoticed: the API server could not start at all.
"""

from fastapi.testclient import TestClient

from app.main import app, create_app


def test_app_constructs_and_registers_routes():
    application = create_app()
    paths = {route.path for route in application.routes}
    # /api/health is attached to the module-level app instance, not the factory
    assert "/api/health" in {route.path for route in app.routes}
    for expected in (
        "/api/uploads",
        "/api/jobs",
        "/api/jobs/{job_id}",
        "/api/jobs/{job_id}/retry",
        "/api/jobs/{job_id}/transcript",
        "/api/jobs/{job_id}/document",
        "/api/jobs/{job_id}/download/{fmt}",
    ):
        assert expected in paths, f"missing route: {expected}"


def test_health_endpoint_responds():
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
