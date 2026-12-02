"""Shared defaults for Mini Project 2; importing this module has no side effects."""

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
PORT = 8000
RUNTIME_DIR = REPO_ROOT / "runtime" / "mp2"
DATABASE_PATH = RUNTIME_DIR / "app.sqlite3"

SESSION_TTL_SECONDS = 600
SESSION_TOKEN_BYTES = 32
SESSION_COOKIE_NAME = "mp2_session"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_PATH = "/"
COOKIE_SECURE = False  # Loopback HTTP only; an HTTPS deployment must enable this.
CSRF_HEADER_NAME = "X-CSRF-Token"


def app_defaults():
    """Return fresh configuration for each app factory invocation."""
    return {
        "DATABASE": str(DATABASE_PATH),
        "SESSION_TTL_SECONDS": SESSION_TTL_SECONDS,
        "SESSION_TOKEN_BYTES": SESSION_TOKEN_BYTES,
        "SESSION_COOKIE_NAME": SESSION_COOKIE_NAME,
        "SESSION_COOKIE_HTTPONLY": SESSION_COOKIE_HTTPONLY,
        "SESSION_COOKIE_SAMESITE": SESSION_COOKIE_SAMESITE,
        "SESSION_COOKIE_PATH": SESSION_COOKIE_PATH,
        "COOKIE_SECURE": COOKIE_SECURE,
        "CSRF_HEADER_NAME": CSRF_HEADER_NAME,
        "MAX_CONTENT_LENGTH": 16 * 1024,
    }
