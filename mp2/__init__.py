"""Mini Project 2 application factory and public foundation endpoints."""

from flask import Flask, jsonify

from . import db
from .config import app_defaults


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(app_defaults())
    if test_config is not None:
        app.config.update(test_config)
    app.teardown_appcontext(db.close_db)

    @app.get("/health")
    def health():
        return jsonify(status="ok", project="mp2", stage="foundation")

    @app.get("/")
    def index():
        return (
            "<!doctype html><html lang='en'><meta charset='utf-8'>"
            "<title>ByteForce Private Notes</title>"
            "<h1>ByteForce Private Notes</h1>"
            "<p>The Mini Project 2 application scaffold is running.</p>"
            "<p>Authentication, server-side sessions, private notes, and admin "
            "operations are planned in issues #37&ndash;#40. "
            "This foundation is not the completed security application.</p>"
            "</html>"
        )

    @app.after_request
    def response_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    return app
