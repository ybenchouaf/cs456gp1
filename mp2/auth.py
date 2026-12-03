"""Session bootstrap, credential verification, and logout API."""

from flask import Blueprint, jsonify, make_response, request
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.security import check_password_hash

from . import sessions
from .db import get_db


api = Blueprint("mp2_auth", __name__, url_prefix="/api")


@api.errorhandler(RequestEntityTooLarge)
def request_too_large(_error):
    return jsonify(error="Request body too large"), 413


def _session_response(session):
    return jsonify(user=sessions.session_user(session), csrf_token=session["csrf_token"])


@api.get("/session")
def get_session():
    session = sessions.current_session()
    if session is not None:
        return _session_response(session)
    raw_token, session = sessions.create_session()
    return sessions.set_session_cookie(_session_response(session), raw_token)


@api.post("/login")
@sessions.require_csrf
def login():
    data = request.get_json(silent=True)
    if (
        not isinstance(data, dict)
        or set(data) != {"username", "password"}
        or not all(isinstance(data[key], str) and data[key] for key in data)
    ):
        return jsonify(error="Expected username and password strings"), 400
    try:
        data["username"].encode("utf-8")
        data["password"].encode("utf-8")
    except UnicodeEncodeError:
        return jsonify(error="Expected valid UTF-8 username and password"), 400

    user = get_db().execute(
        "SELECT id, password_hash FROM users WHERE username = ?", (data["username"],)
    ).fetchone()
    if user is None or not check_password_hash(user["password_hash"], data["password"]):
        return jsonify(error="Invalid credentials"), 401

    replacement = sessions.rotate_session(sessions.cookie_token(), user["id"])
    if replacement is None:
        return jsonify(error="Invalid CSRF token"), 403
    raw_token, session = replacement
    return sessions.set_session_cookie(_session_response(session), raw_token)


@api.post("/logout")
def logout():
    session = sessions.current_session()
    if sessions.session_user(session) is None:
        return jsonify(error="Authentication required"), 401
    if not sessions.has_valid_csrf(session):
        return jsonify(error="Invalid CSRF token"), 403
    sessions.revoke_session(sessions.cookie_token())
    return sessions.clear_session_cookie(make_response("", 204))
