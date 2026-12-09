"""Independent adversarial probes against the pinned Datebook revision.

Run with DATEBOOK_TARGET and the three DATEBOOK_*_PASSWORD variables set.
Only sanitized observations are printed; cookies, tokens, and passwords stay local.
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

PIN = "4ba40958dc5db9776700234f611ba0e73f3db9dc"
target = Path(os.environ["DATEBOOK_TARGET"]).resolve()
assert subprocess.check_output(["git", "-C", str(target), "rev-parse", "HEAD"], text=True).strip() == PIN
sys.path.insert(0, str(target))
from datebook import config, create_app  # noqa: E402


def csrf(client, path="/login"):
    body = client.get(path).get_data(as_text=True)
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', body)
    if not match:
        match = re.search(r'value="([^"]+)"\s+name="csrf_token"', body)
    assert match, f"CSRF field missing at {path}"
    return match.group(1)


def login(client, user):
    return client.post("/login", data={"username": user,
        "password": os.environ[f"DATEBOOK_{user.upper()}_PASSWORD"], "csrf_token": csrf(client)})


def cookie(client):
    value = client.get_cookie(config.COOKIE_NAME)
    assert value
    return value.value


def query(path, sql, args=()):
    with sqlite3.connect(path) as db:
        return db.execute(sql, args).fetchone()


def run():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        database = str(Path(tmp) / "attack.db")
        app = create_app({"DATABASE": database, "TESTING": True})
        victim, attacker = app.test_client(), app.test_client()
        victim.get("/login")
        before = cookie(victim)
        sign_in = login(victim, "user1")
        after = cookie(victim)
        attacker.set_cookie(config.COOKIE_NAME, before)
        fixation = {"login_status": sign_in.status_code, "id_rotated": before != after,
                    "old_cookie_calendar_status": attacker.get("/calendar").status_code,
                    "old_cookie_location": attacker.get("/calendar").headers.get("Location"),
                    "new_cookie_calendar_status": victim.get("/calendar").status_code}

        stale = after
        out = victim.post("/logout", data={"csrf_token": csrf(victim, "/calendar")})
        attacker.set_cookie(config.COOKIE_NAME, stale)
        replay = {"logout_status": out.status_code,
                  "replayed_cookie_calendar_status": attacker.get("/calendar").status_code,
                  "replayed_cookie_location": attacker.get("/calendar").headers.get("Location"),
                  "server_row_count": query(database, "SELECT COUNT(*) FROM sessions WHERE user_id = (SELECT id FROM users WHERE username='user1')")[0]}

        a, b = app.test_client(), app.test_client()
        assert login(a, "user1").status_code == 302
        assert login(b, "user2").status_code == 302
        event_id, original = query(database, "SELECT id,title FROM events WHERE owner_id=(SELECT id FROM users WHERE username='user2') LIMIT 1")
        token = csrf(a, "/calendar")
        read = a.get(f"/events/{event_id}")
        update = a.post(f"/events/{event_id}", data={"title": "AUDIT_OVERWRITE", "day": "2030-01-01", "csrf_token": token})
        delete = a.post(f"/events/{event_id}/delete", data={"csrf_token": token})
        admin = a.post("/admin/public-events", data={"title": "AUDIT_PUBLIC", "day": "2030-01-01", "csrf_token": token})
        access = {"victim_event_id": event_id, "victim_owner": "user2", "attacker": "user1",
                  "read_status": read.status_code, "update_status": update.status_code,
                  "delete_status": delete.status_code, "admin_publish_status": admin.status_code,
                  "victim_title_unchanged": query(database, "SELECT title FROM events WHERE id=?", (event_id,))[0] == original,
                  "public_event_count": query(database, "SELECT COUNT(*) FROM public_events WHERE title='AUDIT_PUBLIC'")[0]}

        no_token = a.post("/events", data={"title": "AUDIT_CSRF", "day": "2030-01-01"})
        wrong_token = a.post("/events", data={"title": "AUDIT_CSRF", "day": "2030-01-01", "csrf_token": "invalid"})
        foreign = csrf(b, "/calendar")
        other_token = a.post("/events", data={"title": "AUDIT_CSRF", "day": "2030-01-01", "csrf_token": foreign})
        csrf_result = {"missing_status": no_token.status_code, "invalid_status": wrong_token.status_code,
                       "foreign_session_status": other_token.status_code,
                       "created_event_count": query(database, "SELECT COUNT(*) FROM events WHERE title='AUDIT_CSRF'")[0]}
        result = {"target_commit": PIN, "cases": {"AB-01_fixation": fixation,
                  "AB-02_logout_replay": replay, "AB-03_access_control": access, "AB-04_csrf": csrf_result}}
        assert fixation["id_rotated"] and fixation["old_cookie_calendar_status"] == 302 and fixation["new_cookie_calendar_status"] == 200
        assert replay["replayed_cookie_calendar_status"] == 302 and replay["server_row_count"] == 0
        assert all(access[k] == 404 for k in ("read_status", "update_status", "delete_status"))
        assert access["admin_publish_status"] == 403 and access["victim_title_unchanged"] and access["public_event_count"] == 0
        assert all(csrf_result[k] == 400 for k in ("missing_status", "invalid_status", "foreign_session_status"))
        assert csrf_result["created_event_count"] == 0
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run()
