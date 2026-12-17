"""Serve browser tests with disposable storage, separate from the local journal."""

import logging
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import create_app  # noqa: E402

if __name__ == "__main__":
    with TemporaryDirectory(prefix="healthtrack-browser-") as directory:
        app = create_app({"DATABASE": str(Path(directory) / "browser.sqlite3")})
        result = app.test_cli_runner().invoke(args=["seed-demo"])
        if result.exit_code:
            raise RuntimeError("Could not prepare the browser test fixture.") from result.exception
        logging.getLogger("werkzeug").setLevel(logging.WARNING)
        app.run(host="127.0.0.1", port=5056)
