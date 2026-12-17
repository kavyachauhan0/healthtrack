import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

import db
from app import create_app


INSERT = (
    "INSERT INTO symptom_logs (patient_id, description, severity, timestamp) "
    "VALUES (?, ?, ?, ?)"
)
STAMP = "2026-12-01T10:00:00.000000Z"


def test_connection_is_reused_within_context_and_closed_afterwards(app):
    with app.app_context():
        connection = db.get_db()
        assert connection is db.get_db()
        assert connection.execute("SELECT 1").fetchone()[0] == 1

    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        connection.execute("SELECT 1")

    with app.app_context():
        assert db.get_db() is not connection


def test_five_distinct_logs_survive_restart_and_schema_reinitialization(app):
    timestamps = [f"2026-12-{day:02d}T10:00:00.000000Z" for day in [5, 2, 4, 1, 3]]
    with app.app_context(), db.get_db() as connection:
        connection.executemany(
            INSERT,
            [("patient-001", "Headache", 5, stamp) for stamp in timestamps],
        )

    # A new Flask application opens the same disk file and safely initializes it again.
    restarted = create_app({"TESTING": True, "DATABASE": app.config["DATABASE"]})
    with restarted.app_context():
        rows = db.get_db().execute(
            "SELECT * FROM symptom_logs WHERE patient_id = ? ORDER BY timestamp, id",
            ("patient-001",),
        ).fetchall()

    assert len(rows) == 5
    assert len({row["timestamp"] for row in rows}) == 5
    assert len({row["id"] for row in rows}) == 5
    assert [row["timestamp"] for row in rows] == sorted(timestamps)
    assert all(row["patient_id"] == "patient-001" for row in rows)
    assert all(row["description"] == "Headache" and row["severity"] == 5 for row in rows)


@pytest.mark.parametrize(
    "patient_id, description, severity, timestamp",
    [
        ("", "Headache", 5, STAMP),
        ("   ", "Headache", 5, STAMP),
        ("x" * 65, "Headache", 5, STAMP),
        (None, "Headache", 5, STAMP),
        ("patient-001", "", 5, STAMP),
        ("patient-001", "   ", 5, STAMP),
        ("patient-001", "x" * 1001, 5, STAMP),
        ("patient-001", None, 5, STAMP),
        ("patient-001", "Headache", 0, STAMP),
        ("patient-001", "Headache", 11, STAMP),
        ("patient-001", "Headache", 1.5, STAMP),
        ("patient-001", "Headache", None, STAMP),
        ("patient-001", "Headache", 5, None),
        ("patient-001", "Headache", 5, ""),
    ],
    ids=[
        "empty-patient", "blank-patient", "long-patient", "missing-patient",
        "empty-description", "blank-description", "long-description", "missing-description",
        "severity-low", "severity-high", "severity-fraction", "missing-severity",
        "missing-timestamp", "empty-timestamp",
    ],
)
def test_database_constraints_reject_invalid_records(
    app, patient_id, description, severity, timestamp
):
    with app.app_context():
        connection = db.get_db()
        with pytest.raises(sqlite3.IntegrityError), connection:
            connection.execute(INSERT, (patient_id, description, severity, timestamp))
        assert connection.execute("SELECT COUNT(*) FROM symptom_logs").fetchone()[0] == 0


@pytest.mark.parametrize("severity", [1, 10])
def test_database_accepts_severity_boundaries(app, severity):
    with app.app_context(), db.get_db() as connection:
        connection.execute(INSERT, ("patient-001", "Headache", severity, STAMP))
        row = connection.execute("SELECT severity FROM symptom_logs").fetchone()
        assert row["severity"] == severity


def test_failed_transaction_rolls_back_all_its_writes(app):
    with app.app_context():
        connection = db.get_db()
        with pytest.raises(sqlite3.IntegrityError), connection:
            connection.execute(INSERT, ("patient-001", "Headache", 5, STAMP))
            connection.execute(INSERT, ("patient-001", "Tiredness", 11, STAMP))
        assert connection.execute("SELECT COUNT(*) FROM symptom_logs").fetchone()[0] == 0


def test_separate_app_instances_use_separate_database_files(app, tmp_path):
    other = create_app({"TESTING": True, "DATABASE": str(tmp_path / "other.sqlite3")})
    with app.app_context(), db.get_db() as connection:
        connection.execute(INSERT, ("patient-001", "Headache", 5, STAMP))
    with other.app_context():
        assert db.get_db().execute("SELECT COUNT(*) FROM symptom_logs").fetchone()[0] == 0


def test_timestamp_normalization_produces_sortable_fixed_width_utc():
    local = datetime(2026, 12, 1, 15, 30, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    utc = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    assert db.utc_timestamp(local) == db.utc_timestamp(utc) == STAMP
    later = datetime(2026, 12, 1, 10, 0, 0, 1, tzinfo=timezone.utc)
    assert db.utc_timestamp(utc) < db.utc_timestamp(later)


def test_timestamp_normalization_rejects_ambiguous_naive_datetime():
    with pytest.raises(ValueError, match="timezone"):
        db.utc_timestamp(datetime(2026, 12, 1, 10, 0))
