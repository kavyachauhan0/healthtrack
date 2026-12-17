"""Validate symptom submissions before any database writes."""

import re
from datetime import datetime, timezone

from db import utc_timestamp

PATIENT_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
TIMESTAMP = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})"
)


def validate_patient_id(value):
    if not isinstance(value, str) or not PATIENT_ID.fullmatch(value.strip()):
        raise ValueError("Patient ID must be 1-64 letters, numbers, hyphens, or underscores.")
    return value.strip()


def validate_entry(data):
    if not isinstance(data, dict):
        raise ValueError("Send a JSON object containing the symptom entry.")

    patient_id = validate_patient_id(data.get("patient_id"))
    description = data.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("Please describe your symptom.")
    description = description.strip()
    if len(description) > 1000:
        raise ValueError("Symptom description must be 1,000 characters or fewer.")

    severity = data.get("severity")
    # Python treats bool as an int subclass; a JSON true must not become severity 1.
    if type(severity) is not int or not 1 <= severity <= 10:
        raise ValueError("Severity must be a whole number from 1 to 10.")

    recorded_at = datetime.now(timezone.utc)
    if "timestamp" in data:
        value = data["timestamp"]
        if not isinstance(value, str) or not TIMESTAMP.fullmatch(value):
            raise ValueError("Timestamp must be an ISO 8601 date-time with a timezone.")
        try:
            recorded_at = datetime.fromisoformat(value.replace("Z", "+00:00"))
            recorded_at = recorded_at.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            raise ValueError("Timestamp must contain a valid date and time.") from None
        if recorded_at > datetime.now(timezone.utc):
            raise ValueError("Timestamp cannot be in the future.")

    return {
        "patient_id": patient_id,
        "description": description,
        "severity": severity,
        "timestamp": utc_timestamp(recorded_at),
    }
