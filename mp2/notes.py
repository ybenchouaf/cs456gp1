"""Private notes scoped to the authenticated account."""

import time

from flask import Blueprint, g, jsonify, request

from .authorization import require_user
from .db import get_db
from .sessions import require_csrf


api = Blueprint("mp2_notes", __name__, url_prefix="/api/notes")
NOTE_FIELDS = "id, title, body, created_at, updated_at"
MAX_NOTE_ID = (1 << 63) - 1  # SQLite INTEGER upper bound


def note_input():
    data = request.get_json(silent=True)
    if (
        not isinstance(data, dict)
        or set(data) != {"title", "body"}
        or not all(isinstance(value, str) for value in data.values())
    ):
        return None

    title = data["title"].strip()
    body = data["body"]
    if not 1 <= len(title) <= 120 or len(body) > 4000:
        return None
    try:
        title.encode("utf-8")
        body.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return title, body


def invalid_note():
    return jsonify(
        error="Expected a title of 1–120 characters and a body of at most 4000 characters"
    ), 400


def missing_note():
    return jsonify(error="Note not found"), 404


@api.get("")
@require_user
def list_notes():
    rows = get_db().execute(
        f"SELECT {NOTE_FIELDS} FROM notes WHERE owner_id = ? ORDER BY id",
        (g.user["id"],),
    )
    return jsonify(notes=[dict(row) for row in rows])


@api.post("")
@require_user
@require_csrf
def create_note():
    values = note_input()
    if values is None:
        return invalid_note()
    title, body = values
    now = time.time()
    db = get_db()
    with db:
        row = db.execute(
            "INSERT INTO notes (owner_id, title, body, created_at, updated_at)"
            f" VALUES (?, ?, ?, ?, ?) RETURNING {NOTE_FIELDS}",
            (g.user["id"], title, body, now, now),
        ).fetchone()
    return jsonify(note=dict(row)), 201


@api.get("/<int:note_id>")
@require_user
def get_note(note_id):
    if note_id > MAX_NOTE_ID:
        return missing_note()
    row = get_db().execute(
        f"SELECT {NOTE_FIELDS} FROM notes WHERE id = ? AND owner_id = ?",
        (note_id, g.user["id"]),
    ).fetchone()
    if row is None:
        return missing_note()
    return jsonify(note=dict(row))


@api.patch("/<int:note_id>")
@require_user
@require_csrf
def update_note(note_id):
    values = note_input()
    if values is None:
        return invalid_note()
    if note_id > MAX_NOTE_ID:
        return missing_note()
    title, body = values
    db = get_db()
    with db:
        row = db.execute(
            "UPDATE notes SET title = ?, body = ?, updated_at = ?"
            f" WHERE id = ? AND owner_id = ? RETURNING {NOTE_FIELDS}",
            (title, body, time.time(), note_id, g.user["id"]),
        ).fetchone()
    if row is None:
        return missing_note()
    return jsonify(note=dict(row))


@api.delete("/<int:note_id>")
@require_user
@require_csrf
def delete_note(note_id):
    if note_id > MAX_NOTE_ID:
        return missing_note()
    db = get_db()
    with db:
        deleted = db.execute(
            "DELETE FROM notes WHERE id = ? AND owner_id = ?",
            (note_id, g.user["id"]),
        ).rowcount
    if deleted == 0:
        return missing_note()
    return "", 204
