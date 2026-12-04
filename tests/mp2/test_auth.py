"""Session lifecycle checks for Issue #38 using an isolated local test database."""

import hashlib
import sqlite3
from http.cookies import SimpleCookie
from types import SimpleNamespace

import pytest

from mp2 import config, create_app, db, sessions


@pytest.fixture
def app(tmp_path):
    application = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "auth.sqlite3"),
    })
    with application.app_context():
        db.init_db()
        db.seed_demo_data()
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def cookie_value(client):
    cookie = client.get_cookie(config.SESSION_COOKIE_NAME)
    assert cookie is not None
    return cookie.value


def response_cookie(response):
    cookies = SimpleCookie()
    for value in response.headers.getlist("Set-Cookie"):
        cookies.load(value)
    assert config.SESSION_COOKIE_NAME in cookies
    return cookies[config.SESSION_COOKIE_NAME]


def bootstrap(client):
    response = client.get("/api/session")
    assert response.status_code == 200
    body = response.get_json()
    assert set(body) == {"user", "csrf_token"}
    assert body["user"] is None
    assert isinstance(body["csrf_token"], str) and body["csrf_token"]
    return body["csrf_token"]


def login(client, username="user1", password="User1-demo!2026"):
    csrf = bootstrap(client)
    response = client.post(
        "/api/login",
        json={"username": username, "password": password},
        headers={config.CSRF_HEADER_NAME: csrf},
    )
    assert response.status_code == 200
    return response


def test_bootstrap_persists_only_digest_and_reuses_anonymous_session(app, client):
    csrf = bootstrap(client)
    raw_token = cookie_value(client)
    with app.app_context():
        first = sessions.resolve_session(raw_token)
        assert first is not None and first["user_id"] is None
        assert sessions.session_user(first) is None
        assert first["session_hash"] == hashlib.sha256(raw_token.encode()).hexdigest()
        original_expiry = first["expires_at"]
        assert first["csrf_token"] == csrf

    repeated = client.get("/api/session")
    assert repeated.status_code == 200
    assert repeated.get_json() == {"user": None, "csrf_token": csrf}
    assert cookie_value(client) == raw_token
    with app.app_context():
        assert sessions.resolve_session(raw_token)["expires_at"] == original_expiry


@pytest.mark.parametrize("username,password,role", [
    ("user1", "User1-demo!2026", "user"),
    ("user2", "User2-demo!2026", "user"),
    ("admin", "Admin-demo!2026", "admin"),
])
def test_seeded_login_rotates_session_and_exposes_only_public_identity(
    app, client, username, password, role
):
    old_csrf = bootstrap(client)
    old_token = cookie_value(client)
    response = client.post(
        "/api/login",
        json={"username": username, "password": password},
        headers={config.CSRF_HEADER_NAME: old_csrf},
    )
    assert response.status_code == 200
    body = response.get_json()
    new_token = cookie_value(client)
    assert new_token != old_token
    assert set(body) == {"user", "csrf_token"}
    assert set(body["user"]) == {"id", "username", "role"}
    assert body["user"]["username"] == username
    assert body["user"]["role"] == role
    assert isinstance(body["user"]["id"], int)
    assert body["csrf_token"] != old_csrf
    assert old_token not in response.get_data(as_text=True)
    assert new_token not in response.get_data(as_text=True)
    assert response.headers["Cache-Control"] == "no-store"

    with app.app_context():
        assert sessions.resolve_session(old_token) is None
        authenticated = sessions.resolve_session(new_token)
        assert authenticated is not None
        assert sessions.session_user(authenticated) == body["user"]
        assert authenticated["expires_at"] - authenticated["created_at"] == 600

    current = client.get("/api/session")
    assert current.status_code == 200
    assert current.get_json() == body
    stale_client = app.test_client()
    stale_client.set_cookie(config.SESSION_COOKIE_NAME, old_token)
    assert stale_client.post(
        "/api/logout", headers={config.CSRF_HEADER_NAME: old_csrf}
    ).status_code == 401


def test_invalid_credentials_share_generic_error_and_create_no_authenticated_state(app, client):
    csrf = bootstrap(client)
    responses = [
        client.post(
            "/api/login",
            json={"username": username, "password": "not-the-demo-password"},
            headers={config.CSRF_HEADER_NAME: csrf},
        )
        for username in ("user1", "unknown-user")
    ]
    assert [response.status_code for response in responses] == [401, 401]
    assert responses[0].get_json() == responses[1].get_json()
    assert set(responses[0].get_json()) == {"error"}
    with app.app_context():
        count = db.get_db().execute(
            "SELECT COUNT(*) FROM sessions WHERE user_id IS NOT NULL"
        ).fetchone()[0]
        assert count == 0
    assert client.get("/api/session").get_json()["user"] is None


def test_login_without_bootstrapped_session_is_rejected(app, client):
    response = client.post(
        "/api/login",
        json={"username": "user1", "password": "User1-demo!2026"},
    )
    assert response.status_code == 403
    with app.app_context():
        assert db.get_db().execute(
            "SELECT COUNT(*) FROM sessions WHERE user_id IS NOT NULL"
        ).fetchone()[0] == 0


@pytest.mark.parametrize("supplied", [None, "different-token", "\u00e9"])
@pytest.mark.parametrize("operation", ["login", "logout"])
def test_csrf_rejections_preserve_session_authority(app, client, supplied, operation):
    if operation == "login":
        bootstrap(client)
        payload = {"username": "user1", "password": "User1-demo!2026"}
    else:
        login(client)
        payload = None
    raw_token = cookie_value(client)
    headers = {} if supplied is None else {config.CSRF_HEADER_NAME: supplied}
    response = client.post(f"/api/{operation}", json=payload, headers=headers)
    assert response.status_code == 403
    assert response.headers["Cache-Control"] == "no-store"
    with app.app_context():
        current = sessions.resolve_session(raw_token)
        assert current is not None
        assert (current["user_id"] is None) == (operation == "login")


@pytest.mark.parametrize("payload", [
    [],
    {},
    {"username": 1, "password": "User1-demo!2026"},
    {"username": "user1", "password": None},
])
def test_login_rejects_malformed_fields_without_authenticating(app, client, payload):
    csrf = bootstrap(client)
    response = client.post(
        "/api/login", json=payload,
        headers={config.CSRF_HEADER_NAME: csrf},
    )
    assert response.status_code == 400
    assert set(response.get_json()) == {"error"}
    with app.app_context():
        assert db.get_db().execute(
            "SELECT COUNT(*) FROM sessions WHERE user_id IS NOT NULL"
        ).fetchone()[0] == 0


def test_login_rejects_incomplete_json_without_server_error(client):
    csrf = bootstrap(client)
    response = client.post(
        "/api/login", data="{", content_type="application/json",
        headers={config.CSRF_HEADER_NAME: csrf},
    )
    assert response.status_code == 400
    assert set(response.get_json()) == {"error"}


def test_logout_revokes_server_record_clears_cookie_and_returns_no_identity(app, client):
    authenticated = login(client).get_json()
    raw_token = cookie_value(client)
    response = client.post(
        "/api/logout",
        headers={config.CSRF_HEADER_NAME: authenticated["csrf_token"]},
    )
    assert response.status_code == 204
    assert response.get_data() == b""
    assert response.headers["Cache-Control"] == "no-store"
    cleared = response_cookie(response)
    assert cleared.value == ""
    assert cleared["max-age"] == "0"
    assert cleared["path"] == "/"
    with app.app_context():
        assert sessions.resolve_session(raw_token) is None
    assert client.get("/api/session").get_json()["user"] is None
    stale_client = app.test_client()
    stale_client.set_cookie(config.SESSION_COOKIE_NAME, raw_token)
    assert stale_client.post(
        "/api/logout", headers={config.CSRF_HEADER_NAME: authenticated["csrf_token"]}
    ).status_code == 401


@pytest.mark.parametrize("bootstrap_first", [False, True])
def test_logout_requires_authenticated_identity(client, bootstrap_first):
    headers = {}
    if bootstrap_first:
        headers[config.CSRF_HEADER_NAME] = bootstrap(client)
    assert client.post("/api/logout", headers=headers).status_code == 401


def test_authenticated_session_expiry_has_exact_boundary_and_does_not_extend(app, monkeypatch):
    with app.app_context():
        user_id = db.get_db().execute(
            "SELECT id FROM users WHERE username = ?", ("user1",)
        ).fetchone()["id"]
        raw_token, created = sessions.create_session(user_id=user_id, now=1000)
        assert created["created_at"] == 1000
        assert created["expires_at"] == 1600
        for now in (1000, 1100, 1400, 1599.999):
            resolved = sessions.resolve_session(raw_token, now=now)
            assert resolved is not None
            assert resolved["expires_at"] == 1600
        assert sessions.resolve_session(raw_token, now=1600) is None
        assert sessions.resolve_session(raw_token, now=1601) is None
    timed_client = app.test_client()
    timed_client.set_cookie(config.SESSION_COOKIE_NAME, raw_token)
    now = 1599.999
    monkeypatch.setattr(sessions, "time", SimpleNamespace(time=lambda: now))
    assert timed_client.get("/api/session").get_json()["user"]["id"] == user_id
    now = 1600
    assert timed_client.post(
        "/api/logout", headers={config.CSRF_HEADER_NAME: created["csrf_token"]}
    ).status_code == 401


def test_failed_session_rotation_retains_previous_record(app):
    with app.app_context():
        raw_token, original = sessions.create_session(now=1000)
        missing_user_id = db.get_db().execute(
            "SELECT MAX(id) + 1 FROM users"
        ).fetchone()[0]
        with pytest.raises(sqlite3.IntegrityError):
            sessions.rotate_session(raw_token, user_id=missing_user_id, now=1100)
        retained = sessions.resolve_session(raw_token, now=1100)
        assert retained is not None
        assert dict(retained) == dict(original)


@pytest.mark.parametrize("secure,scheme,expected_secure", [
    (False, "http", False),
    (True, "http", True),
    (False, "https", True),
])
def test_custom_session_cookie_flags_follow_configuration(app, secure, scheme, expected_secure):
    app.config["COOKIE_SECURE"] = secure
    response = app.test_client().get(
        "/api/session", base_url=f"{scheme}://localhost"
    )
    assert response.status_code == 200
    cookie = response_cookie(response)
    assert cookie["httponly"]
    assert cookie["samesite"] == "Lax"
    assert cookie["path"] == "/"
    assert cookie["domain"] == ""
    assert bool(cookie["secure"]) is expected_secure
    assert response.headers["Cache-Control"] == "no-store"
