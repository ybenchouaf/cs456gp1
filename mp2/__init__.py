"""Mini Project 2 application factory."""

from flask import Flask, jsonify
from werkzeug.exceptions import RequestEntityTooLarge

from . import admin, auth, db, notes
from .config import app_defaults


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(app_defaults())
    if test_config is not None:
        app.config.update(test_config)
    app.teardown_appcontext(db.close_db)
    app.register_blueprint(auth.api)
    app.register_blueprint(notes.api)
    app.register_blueprint(admin.api)

    @app.errorhandler(RequestEntityTooLarge)
    def request_too_large(_error):
        return jsonify(error="Request body too large"), 413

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
            "<p>The session, private notes, and administrator APIs are available. "
            "The browser interface is tracked in issue #40.</p>"
            "</html>"
        )

    @app.after_request
    def response_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    return app
