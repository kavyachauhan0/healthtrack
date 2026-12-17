import pytest

import db


@pytest.mark.parametrize("path", ["/", "/api/patients/patient-001/logs", "/api/patients/patient-001/trends"])
def test_journal_responses_disable_caching_and_restrict_browser_resources(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "same-origin"
    policy = response.headers["Content-Security-Policy"]
    assert "script-src 'self'" in policy
    assert "connect-src 'self'" in policy
    assert "object-src 'none'" in policy
    assert "frame-ancestors 'none'" in policy
    assert "'unsafe-inline'" not in policy


def test_validation_errors_also_disable_caching(client):
    response = client.post("/api/logs", json={})
    assert response.status_code == 400
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_unexpected_server_error_is_json_without_internal_details(app, client, monkeypatch):
    app.config["PROPAGATE_EXCEPTIONS"] = False

    def fail(patient_id):
        raise RuntimeError("sensitive internal detail")

    monkeypatch.setattr(db, "get_logs", fail)
    response = client.get("/api/patients/patient-001/logs")
    assert response.status_code == 500
    assert response.json == {"error": "Something went wrong. Please try again."}
    assert "sensitive" not in response.get_data(as_text=True)
    assert response.headers["Cache-Control"] == "no-store"


def test_unknown_api_route_returns_json_error(client):
    response = client.get("/api/missing")
    assert response.status_code == 404
    assert "error" in response.json
