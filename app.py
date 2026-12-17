"""Create the symptom journal web application and JSON API."""

import sqlite3
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

import db
from demo import seed_demo
from validation import validate_entry, validate_patient_id


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        DATABASE=str(Path(app.instance_path) / "healthtrack.sqlite3"),
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    if test_config is not None:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    app.cli.add_command(seed_demo)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/api/logs")
    def create_log():
        if not request.is_json:
            return jsonify(error="Send the entry as application/json."), 415
        try:
            entry = validate_entry(request.get_json())
        except ValueError as error:
            return jsonify(error=str(error)), 400
        saved = db.insert_log(entry)
        return jsonify(message="Symptom entry saved.", log=saved), 201

    @app.get("/api/patients/<patient_id>/logs")
    def list_logs(patient_id):
        try:
            patient_id = validate_patient_id(patient_id)
        except ValueError as error:
            return jsonify(error=str(error)), 400
        return jsonify(patient_id=patient_id, logs=db.get_logs(patient_id))

    @app.get("/api/patients/<patient_id>/trends")
    def trends(patient_id):
        try:
            patient_id = validate_patient_id(patient_id)
        except ValueError as error:
            return jsonify(error=str(error)), 400
        return jsonify(patient_id=patient_id, **db.get_trends(patient_id))

    @app.errorhandler(HTTPException)
    def http_error(error):
        if request.path.startswith("/api/"):
            response = error.get_response()
            response.data = app.json.dumps({"error": error.description})
            response.content_type = "application/json"
            return response
        return error

    @app.errorhandler(sqlite3.Error)
    def database_error(error):
        app.logger.exception("Database operation failed")
        return jsonify(error="The journal is temporarily unavailable. Please try again."), 503

    @app.errorhandler(500)
    def server_error(error):
        return jsonify(error="Something went wrong. Please try again."), 500

    @app.after_request
    def response_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self'; connect-src 'self'; object-src 'none'; "
            "base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        )
        if request.path == "/" or request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
