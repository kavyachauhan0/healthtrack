"""Serve browser tests with disposable storage, separate from the local journal."""

import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import create_app  # noqa: E402

if __name__ == "__main__":
    with TemporaryDirectory(prefix="healthtrack-browser-") as directory:
        app = create_app({"DATABASE": str(Path(directory) / "browser.sqlite3")})
        client = app.test_client()
        now = datetime.now(timezone.utc)
        for index in range(9):
            response = client.post("/api/logs", json={
                "patient_id": "demo-patient",
                "description": f"Fictional observation {index + 1}",
                "severity": index % 6 + 1,
                "timestamp": (now - timedelta(days=27 - index * 3)).isoformat(),
            })
            if response.status_code != 201:
                raise RuntimeError("Could not prepare the browser test fixture.")
        logging.getLogger("werkzeug").setLevel(logging.WARNING)
        app.run(host="127.0.0.1", port=5056)
