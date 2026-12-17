"""Optional fictional data for a local walkthrough; never overwrite a journal."""

from datetime import datetime, time, timedelta, timezone

import click
from flask.cli import with_appcontext

import db

DEMO_ENTRIES = [
    (27, "Headache after a busy afternoon", 6),
    (23, "Tired after a restless night", 5),
    (18, "Mild headache in the morning", 4),
    (14, "Low energy during the afternoon", 5),
    (10, "A little tension around my shoulders", 3),
    (6, "Headache after screen time", 4),
    (3, "Mild tiredness", 2),
    (1, "Slight headache", 3),
    (1, "Headache eased later", 1),
]


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Add nine fictional entries for demo-patient; reruns preserve existing entries."""
    connection = db.get_db()
    if connection.execute(
        "SELECT 1 FROM symptom_logs WHERE patient_id = ? LIMIT 1", ("demo-patient",)
    ).fetchone():
        click.echo("demo-patient already has entries; nothing changed.")
        return

    today = datetime.now(timezone.utc).date()
    entries = []
    for index, (days_ago, description, severity) in enumerate(DEMO_ENTRIES):
        timestamp = datetime.combine(
            today - timedelta(days=days_ago), time(9, index * 5), tzinfo=timezone.utc
        )
        entries.append(("demo-patient", description, severity, db.utc_timestamp(timestamp)))
    with connection:
        connection.executemany(
            "INSERT INTO symptom_logs (patient_id, description, severity, timestamp) "
            "VALUES (?, ?, ?, ?)", entries,
        )
    click.echo("Added 9 fictional entries. Open demo-patient in the browser.")
