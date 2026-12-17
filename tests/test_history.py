import sqlite3
from urllib.parse import quote

import pytest

import db
from app import create_app


def submit(client, patient_id="patient-001", **changes):
    payload = {
        "patient_id": patient_id,
        "description": "Headache",
        "severity": 5,
        **changes,
    }
    response = client.post("/api/logs", json=payload)
    assert response.status_code == 201
    return response.json["log"]


def test_five_unique_entries_are_filtered_sorted_and_persist_across_restart(client, app):
    saved = []
    for day in [5, 2, 4, 1, 3]:
        saved.append(submit(
            client,
            description=f"Check-in on day {day}",
            severity=day,
            timestamp=f"2025-12-{day:02d}T10:00:00Z",
        ))
    submit(client, patient_id="someone-else", description="Another patient's entry")

    restarted = create_app({"TESTING": True, "DATABASE": app.config["DATABASE"]})
    response = restarted.test_client().get("/api/patients/patient-001/logs")
    assert response.status_code == 200
    assert response.json["patient_id"] == "patient-001"
    logs = response.json["logs"]
    assert len(logs) == 5
    assert len({log["timestamp"] for log in logs}) == 5
    assert logs == sorted(saved, key=lambda log: (log["timestamp"], log["id"]))
    assert all(log["patient_id"] == "patient-001" for log in logs)


def test_unknown_patient_has_an_empty_history_not_an_error(client):
    response = client.get("/api/patients/new-patient/logs")
    assert response.status_code == 200
    assert response.json == {"patient_id": "new-patient", "logs": []}


def test_patient_ids_are_case_sensitive_and_similar_ids_do_not_mix(client):
    expected = submit(client, patient_id="patient-001")
    submit(client, patient_id="Patient-001")
    submit(client, patient_id="patient-001-extra")
    response = client.get("/api/patients/patient-001/logs")
    assert response.json["logs"] == [expected]


def test_equal_timestamps_have_stable_insertion_order(client):
    timestamp = "2025-12-01T10:00:00Z"
    first = submit(client, timestamp=timestamp, description="First observation")
    second = submit(client, timestamp=timestamp, description="Second observation")
    # Both observations are valid; a timestamp is not a unique log identifier.
    for _ in range(2):
        response = client.get("/api/patients/patient-001/logs")
        assert response.json["logs"] == [first, second]


def test_timezone_offsets_and_fractional_seconds_sort_by_actual_time(client):
    later = submit(client, timestamp="2025-12-01T10:00:00.000001Z")
    earlier = submit(client, timestamp="2025-12-01T15:30:00+05:30")
    response = client.get("/api/patients/patient-001/logs")
    assert response.json["logs"] == [earlier, later]
    assert earlier["timestamp"] == "2025-12-01T10:00:00.000000Z"


@pytest.mark.parametrize(
    "patient_id",
    ["   ", "a b", "x" * 65, "p' OR '1'='1", "patient!"],
    ids=["blank", "spaces", "too-long", "sql-like", "punctuation"],
)
def test_invalid_patient_path_returns_clear_json_error(client, patient_id):
    response = client.get(f"/api/patients/{quote(patient_id, safe='')}/logs")
    assert response.status_code == 400
    assert "Patient ID" in response.json["error"]


def test_whitespace_around_patient_id_is_normalized_consistently(client):
    saved = submit(client)
    response = client.get("/api/patients/%20patient-001%20/logs")
    assert response.status_code == 200
    assert response.json == {"patient_id": "patient-001", "logs": [saved]}


def test_storage_lookup_treats_sql_like_patient_id_as_a_literal(client, app):
    submit(client)
    with app.app_context():
        assert db.get_logs("patient-001' OR '1'='1") == []
        assert len(db.get_logs("patient-001")) == 1


def test_history_database_failure_returns_safe_json_error(client, monkeypatch):
    def fail(patient_id):
        raise sqlite3.OperationalError("private database path")

    monkeypatch.setattr(db, "get_logs", fail)
    response = client.get("/api/patients/patient-001/logs")
    assert response.status_code == 503
    assert "temporarily unavailable" in response.json["error"]
    assert "private" not in response.get_data(as_text=True)
