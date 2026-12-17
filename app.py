"""Create the Flask application and initialize its local journal database."""

from pathlib import Path

from flask import Flask

import db


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        DATABASE=str(Path(app.instance_path) / "healthtrack.sqlite3"),
    )
    if test_config is not None:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
