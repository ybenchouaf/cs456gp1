"""Acceptance checks for private notes and the administrator directory."""

import pytest

from mp2 import create_app, db


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "notes.sqlite3")})
    with app.app_context():
        db.init_db()
        db.seed_demo_data()
    return app


def sign_in(app, username):
    client = app.test_client()
    password = next(password for name, password, _ in db.SEED_USERS if name == username)
    token = client.get("/api/session").get_json()["csrf_token"]
    response = client.post(
        "/api/login",
        json={"username": username, "password": password},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 200
    return client, {"X-CSRF-Token": response.get_json()["csrf_token"]}


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/notes"),
        ("POST", "/api/notes"),
        ("GET", "/api/notes/1"),
        ("PATCH", "/api/notes/1"),
        ("DELETE", "/api/notes/1"),
        ("GET", "/api/admin/users"),
    ],
)
def test_anonymous_requests_require_authentication(app, method, path):
    client = app.test_client()
    client.get("/api/session")
    assert client.open(path, method=method).status_code == 401


def test_owner_can_create_view_edit_and_delete(app):
    client, headers = sign_in(app, "user1")
    created = client.post(
        "/api/notes", json={"title": "  Title  ", "body": "<b>literal</b>"}, headers=headers
    )
    assert created.status_code == 201
    note = created.get_json()["note"]
    assert set(note) == {"id", "title", "body", "created_at", "updated_at"}
    assert note["title"] == "Title"
    assert note["body"] == "<b>literal</b>"
    assert created.mimetype == "application/json"
    path = f"/api/notes/{note['id']}"
    assert client.get(path).get_json() == {"note": note}
    updated = client.patch(path, json={"title": "Edited", "body": ""}, headers=headers)
    assert updated.status_code == 200
    assert updated.get_json()["note"]["created_at"] == note["created_at"]
    assert client.get(path).get_json()["note"]["title"] == "Edited"
    assert client.delete(path, headers=headers).status_code == 204
    assert client.get(path).status_code == 404


@pytest.mark.parametrize("username", ["user2", "admin"])
def test_note_access_is_owner_only(app, username):
    owner, _ = sign_in(app, "user1")
    note = owner.get("/api/notes").get_json()["notes"][0]
    other, headers = sign_in(app, username)
    path = f"/api/notes/{note['id']}"
    assert note not in other.get("/api/notes").get_json()["notes"]
    assert other.get(path).status_code == 404
    edited = other.patch(path, json={"title": "Edited", "body": ""}, headers=headers)
    assert edited.status_code == 404
    assert other.delete(path, headers=headers).status_code == 404
    assert owner.get(path).get_json() == {"note": note}


def test_admin_directory_exposes_only_public_fields(app):
    standard, _ = sign_in(app, "user1")
    admin, _ = sign_in(app, "admin")
    assert standard.get("/api/admin/users").status_code == 403
    response = admin.get("/api/admin/users")
    assert response.status_code == 200
    users = response.get_json()["users"]
    assert {user["username"] for user in users} == {"user1", "user2", "admin"}
    assert all(set(user) == {"id", "username", "role"} for user in users)


def test_rejected_writes_leave_notes_unchanged(app):
    client, headers = sign_in(app, "user1")
    original = client.get("/api/notes").get_json()
    path = f"/api/notes/{original['notes'][0]['id']}"
    payload = {"title": "Edited", "body": ""}
    assert client.post("/api/notes", json=payload).status_code == 403
    edited = client.patch(path, json=payload, headers={"X-CSRF-Token": "invalid"})
    assert edited.status_code == 403
    assert client.delete(path).status_code == 403
    created = client.post("/api/notes", json={**payload, "owner_id": 2}, headers=headers)
    assert created.status_code == 400
    edited = client.patch(path, json={**payload, "role": "admin"}, headers=headers)
    assert edited.status_code == 400
    assert client.get("/api/notes").get_json() == original


@pytest.mark.parametrize(
    "payload",
    [
        {"title": " ", "body": ""},
        {"title": "a" * 121, "body": ""},
        {"title": "ok", "body": "a" * 4001},
        {"title": "ok", "body": 1},
        {"title": "ok"},
    ],
)
def test_note_validation(app, payload):
    client, headers = sign_in(app, "user1")
    assert client.post("/api/notes", json=payload, headers=headers).status_code == 400


def test_oversized_note_request_returns_json_error(app):
    client, headers = sign_in(app, "user1")
    response = client.post(
        "/api/notes", json={"title": "Title", "body": "a" * 17_000}, headers=headers
    )
    assert response.status_code == 413
    assert response.get_json() == {"error": "Request body too large"}
