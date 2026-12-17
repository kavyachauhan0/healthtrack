import sqlite3
from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import quote

import pytest

import db

TODAY = date(2026, 12, 17)


def add_log(patient_id="patient-001", severity=5, timestamp="2026-12-17T12:00:00Z"):
    db.insert_log({
        "patient_id": patient_id,
        "description": "Headache",
        "severity": severity,
        "timestamp": db.utc_timestamp(datetime.fromisoformat(timestamp)),
    })


def test_empty_history_returns_thirty_null_days_in_order(app):
    with app.app_context():
        trend = db.get_trends("new-patient", today=TODAY)
    assert trend["timezone"] == "UTC"
    assert trend["count"] == 0
    assert trend["average_severity"] is None
    assert len(trend["days"]) == 30
    assert trend["days"][0]["date"] == "2026-11-18"
    assert trend["days"][-1]["date"] == "2026-12-17"
    dates = [day["date"] for day in trend["days"]]
    assert dates == sorted(dates)
    assert len(set(dates)) == 30
    assert all(day["average_severity"] is None and day["count"] == 0 for day in trend["days"])


def test_daily_averages_and_overall_average_weight_entries_correctly(app):
    with app.app_context():
        add_log(severity=2)
        add_log(severity=8)
        add_log(severity=8, timestamp="2026-12-16T12:00:00Z")
        trend = db.get_trends("patient-001", today=TODAY)
    assert trend["days"][-1] == {"date": "2026-12-17", "average_severity": 5.0, "count": 2}
    assert trend["days"][-2]["average_severity"] == 8.0
    assert trend["count"] == 3
    assert trend["average_severity"] == 6.0  # (2 + 8 + 8) / 3, rather than (5 + 8) / 2.
    assert trend["days"][-3]["average_severity"] is None


def test_window_includes_start_midnight_and_today_but_excludes_outside_entries(app):
    with app.app_context():
        add_log(severity=10, timestamp="2026-11-17T23:59:59.999999Z")
        add_log(severity=2, timestamp="2026-11-18T00:00:00Z")
        add_log(severity=8, timestamp="2026-12-17T23:59:59.999999Z")
        add_log(severity=10, timestamp="2026-12-18T00:00:00Z")
        trend = db.get_trends("patient-001", today=TODAY)
    assert trend["count"] == 2
    assert trend["average_severity"] == 5.0
    assert trend["days"][0]["average_severity"] == 2.0
    assert trend["days"][-1]["average_severity"] == 8.0


def test_trends_exclude_other_patients_and_treat_sql_like_ids_as_literals(app):
    with app.app_context():
        add_log(severity=3)
        add_log(patient_id="Patient-001", severity=10)
        add_log(patient_id="another-patient", severity=10)
        trend = db.get_trends("patient-001", today=TODAY)
        assert trend["count"] == 1
        assert trend["average_severity"] == 3.0
        assert db.get_trends("patient-001' OR '1'='1", today=TODAY)["count"] == 0


def test_averages_are_rounded_to_two_decimals(app):
    with app.app_context():
        for severity in [1, 1, 2]:
            add_log(severity=severity)
        trend = db.get_trends("patient-001", today=TODAY)
    assert trend["days"][-1]["average_severity"] == 1.33
    assert trend["average_severity"] == 1.33


@pytest.mark.parametrize(
    "today, first_day",
    [(date(2026, 1, 1), "2025-12-03"),
     (date(2024, 3, 1), "2024-02-01"),
     (date(2025, 3, 1), "2025-01-31")],
    ids=["year-boundary", "leap-year", "non-leap-year"],
)
def test_calendar_window_handles_month_and_year_boundaries(app, today, first_day):
    with app.app_context():
        days = db.get_trends("patient-001", today=today)["days"]
    assert len(days) == 30
    assert days[0]["date"] == first_day
    assert days[-1]["date"] == today.isoformat()


def test_empty_trend_endpoint_has_current_utc_window(client):
    before = datetime.now(timezone.utc).date()
    response = client.get("/api/patients/new-patient/trends")
    after = datetime.now(timezone.utc).date()
    assert response.status_code == 200
    assert response.json["patient_id"] == "new-patient"
    assert response.json["timezone"] == "UTC"
    assert response.json["count"] == 0
    assert response.json["average_severity"] is None
    days = response.json["days"]
    assert len(days) == 30
    assert before <= date.fromisoformat(days[-1]["date"]) <= after


def test_trend_endpoint_groups_submitted_timezone_offsets_by_utc_date(client):
    yesterday = datetime.now(timezone.utc).date() - timedelta(days=1)
    local = datetime.combine(yesterday, time(1), tzinfo=timezone(timedelta(hours=14)))
    utc_date = local.astimezone(timezone.utc).date().isoformat()
    for severity in [2, 8]:
        response = client.post("/api/logs", json={
            "patient_id": "patient-001", "description": "Headache",
            "severity": severity, "timestamp": local.isoformat(),
        })
        assert response.status_code == 201
    response = client.get("/api/patients/patient-001/trends")
    assert response.status_code == 200
    assert response.json["count"] == 2
    recorded = [day for day in response.json["days"] if day["count"]]
    assert recorded == [{"date": utc_date, "average_severity": 5.0, "count": 2}]


@pytest.mark.parametrize("patient_id", ["   ", "x" * 65, "p' OR '1'='1"])
def test_invalid_patient_path_returns_json_error(client, patient_id):
    response = client.get(f"/api/patients/{quote(patient_id, safe='')}/trends")
    assert response.status_code == 400
    assert "Patient ID" in response.json["error"]


def test_trend_database_failure_returns_safe_json_error(client, monkeypatch):
    def fail(patient_id):
        raise sqlite3.OperationalError("private database path")

    monkeypatch.setattr(db, "get_trends", fail)
    response = client.get("/api/patients/patient-001/trends")
    assert response.status_code == 503
    assert "temporarily unavailable" in response.json["error"]
    assert "private" not in response.get_data(as_text=True)
