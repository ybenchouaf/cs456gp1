"""Server-side session storage and request helpers for MP2."""

import hashlib
import secrets
import time
from functools import wraps

from flask import current_app, g, jsonify, request

from .db import get_db


def _token_hash(raw_token):
    if not isinstance(raw_token, str) or not raw_token or not raw_token.isascii():
        return None
    return hashlib.sha256(raw_token.encode("ascii")).hexdigest()


def resolve_session(raw_token, now=None):
    """Return an unexpired SQLite session row, or None."""
    digest = _token_hash(raw_token)
    if digest is None:
        return None
    now = time.time() if now is None else now
    return get_db().execute(
        "SELECT * FROM sessions WHERE session_hash = ? AND expires_at > ?",
        (digest, now),
    ).fetchone()


def _insert_session(connection, user_id, now):
    token_bytes = current_app.config["SESSION_TOKEN_BYTES"]
    raw_token = secrets.token_urlsafe(token_bytes)
    csrf_token = secrets.token_urlsafe(token_bytes)
    digest = _token_hash(raw_token)
    expires_at = now + current_app.config["SESSION_TTL_SECONDS"]
    connection.execute(
        "INSERT INTO sessions (session_hash, user_id, csrf_token, created_at, expires_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (digest, user_id, csrf_token, now, expires_at),
    )
    row = connection.execute(
        "SELECT * FROM sessions WHERE session_hash = ?", (digest,)
    ).fetchone()
    return raw_token, row


def create_session(user_id=None, now=None):
    """Create a session and return its cookie token and stored row."""
    connection = get_db()
    now = time.time() if now is None else now
    with connection:
        return _insert_session(connection, user_id, now)


def rotate_session(raw_token, user_id, now=None):
    """Consume one live session and create its authenticated successor atomically."""
    digest = _token_hash(raw_token)
    if digest is None:
        return None
    connection = get_db()
    now = time.time() if now is None else now
    with connection:
        removed = connection.execute(
            "DELETE FROM sessions WHERE session_hash = ? AND expires_at > ?",
            (digest, now),
        )
        if removed.rowcount != 1:
            return None
        return _insert_session(connection, user_id, now)


def revoke_session(raw_token):
    """Remove a server-side session."""
    digest = _token_hash(raw_token)
    if digest is None:
        return
    connection = get_db()
    with connection:
        connection.execute("DELETE FROM sessions WHERE session_hash = ?", (digest,))


def cookie_token():
    return request.cookies.get(current_app.config["SESSION_COOKIE_NAME"])


def current_session():
    return resolve_session(cookie_token())


def session_user(session):
    """Resolve current public identity and role from the users table."""
    if session is None or session["user_id"] is None:
        return None
    row = get_db().execute(
        "SELECT id, username, role FROM users WHERE id = ?", (session["user_id"],)
    ).fetchone()
    return dict(row) if row is not None else None


def has_valid_csrf(session):
    header = request.headers.get(current_app.config["CSRF_HEADER_NAME"], "")
    return (
        session is not None
        and bool(header)
        and header.isascii()
        and secrets.compare_digest(header, session["csrf_token"])
    )


def require_csrf(view):
    """Require the current server session's CSRF token before a mutation."""
    @wraps(view)
    def guarded(*args, **kwargs):
        session = current_session()
        if not has_valid_csrf(session):
            return jsonify(error="Invalid CSRF token"), 403
        g.session = session
        return view(*args, **kwargs)

    return guarded


def _cookie_options():
    config = current_app.config
    return {
        "httponly": config["SESSION_COOKIE_HTTPONLY"],
        "samesite": config["SESSION_COOKIE_SAMESITE"],
        "path": config["SESSION_COOKIE_PATH"],
        "secure": config["COOKIE_SECURE"] or request.is_secure,
    }


def set_session_cookie(response, raw_token):
    config = current_app.config
    response.set_cookie(
        config["SESSION_COOKIE_NAME"],
        raw_token,
        max_age=config["SESSION_TTL_SECONDS"],
        **_cookie_options(),
    )
    return response


def clear_session_cookie(response):
    response.delete_cookie(
        current_app.config["SESSION_COOKIE_NAME"], **_cookie_options()
    )
    return response
