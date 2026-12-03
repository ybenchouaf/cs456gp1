"""Request-scoped SQLite access, schema initialization, and demo seed data."""

import sqlite3
import time
from pathlib import Path
from flask import current_app, g
from werkzeug.security import generate_password_hash

SCHEMA = Path(__file__).with_name("schema.sql")
SEED_USERS = [
    ("user1", "User1-demo!2026", "user"),
    ("user2", "User2-demo!2026", "user"),
    ("admin", "Admin-demo!2026", "admin"),
]
SEED_NOTES = {
    "user1": [("user1's note", "Private to user1.")],
    "user2": [("user2's note", "Private to user2.")],
}


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create missing tables; existing data is untouched."""
    Path(current_app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    get_db().executescript(SCHEMA.read_text(encoding="utf-8"))


def seed_demo_data():
    """Seed accounts and notes only into an empty database."""
    db = get_db()
    if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
        return
    now = time.time()
    with db:  # one transaction: commit on success, roll back on error
        for username, password, role in SEED_USERS:
            cur = db.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, generate_password_hash(password, method="scrypt"), role),
            )
            for title, body in SEED_NOTES.get(username, []):
                db.execute(
                    "INSERT INTO notes (owner_id, title, body, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (cur.lastrowid, title, body, now, now),
                )


def reset_db():
    """Delete only the configured MP2 database file, then re-create and re-seed it."""
    close_db()
    Path(current_app.config["DATABASE"]).unlink(missing_ok=True)
    init_db()
    seed_demo_data()