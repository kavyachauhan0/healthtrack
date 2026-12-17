from datetime import datetime, timezone
import sqlite3

import db
import demo


def test_demo_adds_nine_unique_past_entries_without_touching_other_patients(app):
    with app.app_context():
        other = db.insert_log({
            "patient_id": "someone-else", "description": "Existing entry", "severity": 5,
            "timestamp": "2025-01-01T00:00:00.000000Z",
        })
    result = app.test_cli_runner().invoke(args=["seed-demo"])
    assert result.exit_code == 0
    assert "9 fictional entries" in result.output
    with app.app_context():
        logs = db.get_logs("demo-patient")
        assert len(logs) == 9
        assert len({log["timestamp"] for log in logs}) == 9
        assert all(datetime.fromisoformat(log["timestamp"]) < datetime.now(timezone.utc) for log in logs)
        assert db.get_logs("someone-else") == [other]
        recorded_days = [day for day in db.get_trends("demo-patient")["days"] if day["count"]]
        assert len(recorded_days) == 8
        assert recorded_days[-1]["count"] == 2
        assert recorded_days[-1]["average_severity"] == 2.0


def test_demo_rerun_preserves_existing_entries(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed-demo"]).exit_code == 0
    with app.app_context():
        original = db.get_logs("demo-patient")
    result = runner.invoke(args=["seed-demo"])
    assert result.exit_code == 0
    assert "nothing changed" in result.output
    with app.app_context():
        assert db.get_logs("demo-patient") == original


def test_demo_batch_rolls_back_if_any_record_is_invalid(app, monkeypatch):
    monkeypatch.setattr(demo, "DEMO_ENTRIES", [(1, "Valid observation", 3), (2, "Invalid", 11)])
    result = app.test_cli_runner().invoke(args=["seed-demo"])
    assert result.exit_code != 0
    assert isinstance(result.exception, sqlite3.IntegrityError)
    with app.app_context():
        assert db.get_logs("demo-patient") == []
