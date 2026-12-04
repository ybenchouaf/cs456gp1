"""Administrator-only user directory."""

from flask import Blueprint, jsonify

from .authorization import require_admin
from .db import get_db


api = Blueprint("mp2_admin", __name__, url_prefix="/api/admin")


@api.get("/users")
@require_admin
def list_users():
    rows = get_db().execute("SELECT id, username, role FROM users ORDER BY id")
    return jsonify(users=[dict(row) for row in rows])
