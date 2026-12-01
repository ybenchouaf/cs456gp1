"""Foundation checks only; security requirement coverage belongs to Issue #41."""

from mp2 import create_app
from mp2.__main__ import main


def test_factory_isolates_configuration_and_does_not_initialize_database(tmp_path):
    database = tmp_path / "unused" / "private.sqlite3"
    first = create_app({"DATABASE": str(database), "TESTING": True})
    second = create_app({"TESTING": True})
    assert first.config["DATABASE"] != second.config["DATABASE"]
    assert not database.parent.exists()


def test_public_health_identifies_foundation_without_issuing_session():
    client = create_app({"TESTING": True}).test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "project": "mp2", "stage": "foundation"}
    assert response.headers["Cache-Control"] == "no-store"
    assert "Set-Cookie" not in response.headers
    assert client.post("/api/login", json={"username": "user1", "password": "anything"}).status_code == 404


def test_cli_check_uses_override_without_creating_storage(tmp_path, capsys):
    database = tmp_path / "not-created" / "app.sqlite3"
    assert main(["--check", "--database", str(database)]) == 0
    assert '"stage": "foundation"' in capsys.readouterr().out
    assert not database.parent.exists()
