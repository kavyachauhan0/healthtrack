"""SQLite connection lifecycle and timestamp normalization."""

import sqlite3
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from flask import current_app, g


def utc_timestamp(value):
    """Normalize an aware datetime to fixed-width UTC text for reliable sorting."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must include a timezone.")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def get_db():
    """Reuse one connection within a request or application context."""
    if "db" not in g:
        connection = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
        connection.row_factory = sqlite3.Row
        g.db = connection
    return g.db


def close_db(error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    """Create missing tables and indexes without deleting existing entries."""
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    get_db().executescript(schema)


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()


def insert_log(entry):
    """Commit a validated entry atomically, using bound SQL parameters."""
    connection = get_db()
    with connection:
        cursor = connection.execute(
            "INSERT INTO symptom_logs (patient_id, description, severity, timestamp) "
            "VALUES (?, ?, ?, ?)",
            (entry["patient_id"], entry["description"], entry["severity"], entry["timestamp"]),
        )
    return {"id": cursor.lastrowid, **entry}


def get_logs(patient_id):
    """Return one patient's full history, oldest first, with stable timestamp ties."""
    rows = get_db().execute(
        "SELECT id, patient_id, description, severity, timestamp FROM symptom_logs "
        "WHERE patient_id = ? ORDER BY timestamp ASC, id ASC",
        (patient_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_trends(patient_id, today=None):
    """Average severity per UTC calendar day, including today and 29 days before it."""
    today = today or datetime.now(timezone.utc).date()
    first_day = today - timedelta(days=29)
    start = utc_timestamp(datetime.combine(first_day, time.min, tzinfo=timezone.utc))
    end = utc_timestamp(datetime.combine(today + timedelta(days=1), time.min, tzinfo=timezone.utc))
    rows = get_db().execute(
        "SELECT substr(timestamp, 1, 10) AS date, AVG(severity) AS average_severity, "
        "COUNT(*) AS count, SUM(severity) AS total FROM symptom_logs "
        "WHERE patient_id = ? AND timestamp >= ? AND timestamp < ? "
        "GROUP BY substr(timestamp, 1, 10) ORDER BY date ASC",
        (patient_id, start, end),
    ).fetchall()
    by_date = {row["date"]: row for row in rows}
    days = []
    for offset in range(30):
        day = (first_day + timedelta(days=offset)).isoformat()
        row = by_date.get(day)
        days.append({
            "date": day,
            "average_severity": round(row["average_severity"], 2) if row else None,
            "count": row["count"] if row else 0,
        })

    count = sum(row["count"] for row in rows)
    # Calculate the overall average from entries, not an average of daily averages.
    average = round(sum(row["total"] for row in rows) / count, 2) if count else None
    return {"days": days, "count": count, "average_severity": average, "timezone": "UTC"}
