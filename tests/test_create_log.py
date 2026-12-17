import sqlite3
from datetime import datetime, timezone

import pytest

import db


def entry(**changes):
    return {"patient_id": "patient-001", "description": "Headache", "severity": 5, **changes}


def count_logs(app):
    with app.app_context():
        return db.get_db().execute("SELECT COUNT(*) FROM symptom_logs").fetchone()[0]


def test_valid_entry_is_trimmed_persisted_and_timestamped(client, app):
    before = datetime.now(timezone.utc)
    response = client.post(
        "/api/logs", json=entry(patient_id=" patient-001 ", description="  Headache  ")
    )
    after = datetime.now(timezone.utc)
    assert response.status_code == 201
    assert response.json["message"] == "Symptom entry saved."
    saved = response.json["log"]
    assert saved["id"] > 0
    assert saved["patient_id"] == "patient-001"
    assert saved["description"] == "Headache"
    assert saved["severity"] == 5
    assert saved["timestamp"].endswith("Z")
    assert before <= datetime.fromisoformat(saved["timestamp"]) <= after
    with app.app_context():
        row = db.get_db().execute("SELECT * FROM symptom_logs").fetchone()
        assert dict(row) == saved


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("description", "", "describe your symptom"),
        ("description", " \n\t", "describe your symptom"),
        ("description", None, "describe your symptom"),
        ("description", 123, "describe your symptom"),
        ("description", "x" * 1001, "1,000"),
        ("severity", 0, "whole number"),
        ("severity", 11, "whole number"),
        ("severity", -1, "whole number"),
        ("severity", 1.5, "whole number"),
        ("severity", 5.0, "whole number"),
        ("severity", "5", "whole number"),
        ("severity", True, "whole number"),
        ("severity", None, "whole number"),
        ("patient_id", "", "Patient ID"),
        ("patient_id", "   ", "Patient ID"),
        ("patient_id", "a b", "Patient ID"),
        ("patient_id", "x" * 65, "Patient ID"),
        ("patient_id", None, "Patient ID"),
        ("patient_id", "p'; DROP TABLE symptom_logs;--", "Patient ID"),
    ],
    ids=[
        "empty-description", "whitespace-description", "null-description",
        "numeric-description", "long-description", "severity-zero", "severity-eleven",
        "negative-severity", "fractional-severity", "float-severity", "string-severity",
        "boolean-severity", "null-severity", "empty-patient", "blank-patient",
        "patient-with-space", "long-patient", "null-patient", "unsafe-patient",
    ],
)
def test_invalid_inputs_return_clear_errors_without_writes(client, app, field, value, message):
    response = client.post("/api/logs", json=entry(**{field: value}))
    assert response.status_code == 400
    assert message in response.json["error"]
    assert count_logs(app) == 0


@pytest.mark.parametrize("field", ["patient_id", "description", "severity"])
def test_required_fields_cannot_be_omitted(client, app, field):
    payload = entry()
    del payload[field]
    response = client.post("/api/logs", json=payload)
    assert response.status_code == 400
    assert "error" in response.json
    assert count_logs(app) == 0


@pytest.mark.parametrize("severity", [1, 10])
def test_severity_boundaries_are_accepted(client, severity):
    response = client.post("/api/logs", json=entry(severity=severity))
    assert response.status_code == 201
    assert response.json["log"]["severity"] == severity


def test_description_limit_and_patient_id_limit_are_accepted(client):
    response = client.post("/api/logs", json=entry(patient_id="a" * 64, description="x" * 1000))
    assert response.status_code == 201


def test_historical_timestamp_is_normalized_to_utc(client):
    response = client.post("/api/logs", json=entry(timestamp="2025-12-01T15:30:00+05:30"))
    assert response.status_code == 201
    assert response.json["log"]["timestamp"] == "2025-12-01T10:00:00.000000Z"


@pytest.mark.parametrize(
    "timestamp",
    ["invalid", "2025-02-30T10:00:00Z", "2025-01-01", "2025-01-01T10:00:00",
     None, 123, "2999-01-01T10:00:00Z", "2025-01-01T10:00:00+25:00"],
)
def test_invalid_or_future_timestamp_is_rejected_without_writes(client, app, timestamp):
    response = client.post("/api/logs", json=entry(timestamp=timestamp))
    assert response.status_code == 400
    assert "Timestamp" in response.json["error"]
    assert count_logs(app) == 0


@pytest.mark.parametrize("payload", [[], "text", True, {}])
def test_request_body_must_be_an_entry_object(client, app, payload):
    response = client.post("/api/logs", json=payload)
    assert response.status_code == 400
    assert "error" in response.json
    assert count_logs(app) == 0


def test_malformed_json_null_json_and_wrong_content_type_return_json_errors(client, app):
    for body in ["{", "null", ""]:
        response = client.post("/api/logs", data=body, content_type="application/json")
        assert response.status_code == 400
        assert "error" in response.json
    response = client.post("/api/logs", data="description=Headache")
    assert response.status_code == 415
    assert "application/json" in response.json["error"]
    assert count_logs(app) == 0


def test_oversized_body_is_rejected_without_writes(client, app):
    response = client.post("/api/logs", json=entry(description="x" * 20000))
    assert response.status_code == 413
    assert "error" in response.json
    assert count_logs(app) == 0


def test_description_is_bound_as_data_instead_of_sql(client, app):
    description = "Headache'); DROP TABLE symptom_logs; --"
    response = client.post("/api/logs", json=entry(description=description))
    assert response.status_code == 201
    with app.app_context():
        saved = db.get_db().execute("SELECT description FROM symptom_logs").fetchone()
        assert saved["description"] == description


def test_database_failure_returns_safe_json_error_without_writes(client, app, monkeypatch):
    def fail(entry):
        raise sqlite3.OperationalError("private database path")

    monkeypatch.setattr(db, "insert_log", fail)
    response = client.post("/api/logs", json=entry())
    assert response.status_code == 503
    assert "temporarily unavailable" in response.json["error"]
    assert "private" not in response.get_data(as_text=True)
    assert count_logs(app) == 0


def test_wrong_http_method_returns_json_error_with_allow_header(client):
    response = client.get("/api/logs")
    assert response.status_code == 405
    assert "error" in response.json
    assert "POST" in response.headers["Allow"]
