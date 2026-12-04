"""R1–R8 acceptance gaps not already covered by test_auth.py and test_notes_authorization.py."""

from http.cookies import SimpleCookie
from types import SimpleNamespace

import pytest

from mp2 import create_app, db, sessions

NOTE = {"title": "t", "body": ""}


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "security.sqlite3")})
    with app.app_context():
        db.init_db()
        db.seed_demo_data()
    return app


def sign_in(app, username):
    client = app.test_client()
    password = next(p for name, p, _ in db.SEED_USERS if name == username)
    csrf = client.get("/api/session").get_json()["csrf_token"]
    response = client.post(
        "/api/login", json={"username": username, "password": password},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 200
    return client, response


def note_count(app):
    with app.app_context():
        return db.get_db().execute("SELECT COUNT(*) FROM notes").fetchone()[0]


def test_r1_passwords_are_salted_scrypt_hashes(app):
    with app.app_context():
        hashes = [r["password_hash"] for r in db.get_db().execute("SELECT password_hash FROM users")]
    for stored in hashes:
        method, salt, digest = stored.split("$")
        assert method.startswith("scrypt:") and salt and digest
        assert all(password not in stored for _, password, _ in db.SEED_USERS)


def test_r2_pre_login_cookie_cannot_access_notes(app):
    client = app.test_client()
    csrf = client.get("/api/session").get_json()["csrf_token"]
    old = client.get_cookie("mp2_session").value
    client.post("/api/login", json={"username": "user1", "password": "User1-demo!2026"},
                headers={"X-CSRF-Token": csrf})
    assert client.get("/api/notes").status_code == 200
    stale = app.test_client()
    stale.set_cookie("mp2_session", old)
    assert stale.get("/api/notes").status_code == 401


def test_r3_expired_session_cannot_read_or_change_notes(app, monkeypatch):
    with app.app_context():
        user_id = db.get_db().execute("SELECT id FROM users WHERE username = 'user1'").fetchone()[0]
        raw, session = sessions.create_session(user_id=user_id, now=1000)
    client = app.test_client()
    client.set_cookie("mp2_session", raw)
    monkeypatch.setattr(sessions, "time", SimpleNamespace(time=lambda: 1600))
    before = note_count(app)
    assert client.get("/api/notes").status_code == 401
    assert client.post("/api/notes", json=NOTE,
                       headers={"X-CSRF-Token": session["csrf_token"]}).status_code == 401
    assert note_count(app) == before


def test_r4_logged_out_cookie_cannot_read_or_change_notes(app):
    client, login = sign_in(app, "user1")
    raw = client.get_cookie("mp2_session").value
    headers = {"X-CSRF-Token": login.get_json()["csrf_token"]}
    assert client.post("/api/logout", headers=headers).status_code == 204
    stale = app.test_client()
    stale.set_cookie("mp2_session", raw)
    before = note_count(app)
    assert stale.get("/api/notes").status_code == 401
    assert stale.post("/api/notes", json=NOTE, headers=headers).status_code == 401
    assert note_count(app) == before
    fresh, _ = sign_in(app, "user1")
    assert fresh.get("/api/notes").status_code == 200


def test_r5_authenticated_cookie_policy(app):
    _, response = sign_in(app, "user1")
    cookies = SimpleCookie()
    for value in response.headers.getlist("Set-Cookie"):
        cookies.load(value)
    cookie = cookies["mp2_session"]
    assert cookie["httponly"] and cookie["samesite"] == "Lax"
    assert cookie["path"] == "/" and cookie["domain"] == "" and not cookie["secure"]


@pytest.mark.parametrize("username", ["user1", "user2"])
def test_r7_standard_users_cannot_claim_admin(app, username):
    client, _ = sign_in(app, username)
    assert client.get("/api/admin/users").status_code == 403
    assert client.get("/api/admin/users?role=admin", headers={"X-Role": "admin"}).status_code == 403


@pytest.mark.parametrize("supplied", ["missing", "wrong", "other-session"])
@pytest.mark.parametrize("method,path,payload", [
    ("POST", "/api/notes", NOTE),
    ("PATCH", "/api/notes/{id}", NOTE),
    ("DELETE", "/api/notes/{id}", None),
    ("POST", "/api/logout", None),
])
def test_r8_invalid_csrf_rejected_without_state_change(app, supplied, method, path, payload):
    client, _ = sign_in(app, "user1")
    _, other = sign_in(app, "user2")
    tokens = {"missing": None, "wrong": "wrong", "other-session": other.get_json()["csrf_token"]}
    headers = {} if tokens[supplied] is None else {"X-CSRF-Token": tokens[supplied]}
    before = client.get("/api/notes").get_json()
    note_id = before["notes"][0]["id"]
    response = client.open(path.format(id=note_id), method=method, json=payload, headers=headers)
    assert response.status_code == 403
    assert client.get("/api/notes").get_json() == before  # unchanged and still logged in