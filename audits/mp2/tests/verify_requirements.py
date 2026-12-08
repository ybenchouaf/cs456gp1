"""
ByteForce independent security requirements verification.

Audit issue: #44
Auditor: Nadya Radaeva
Target: teamdev's Datebook
"""

import hashlib
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import base64

from pathlib import Path
from unittest.mock import patch


TARGET_COMMIT = "4ba40958dc5db9776700234f611ba0e73f3db9dc"

TARGET_DIR = Path(
    os.environ.get(
        "DATEBOOK_TARGET",
        Path(__file__).resolve().parents[4] / "cs456-calendar-webapp",
    )
).resolve()


# Verify that the target repository exists.
if not TARGET_DIR.is_dir():
    raise RuntimeError(f"Target repository not found: {TARGET_DIR}")


# Verify that we are auditing the correct target revision.
actual_commit = subprocess.check_output(
    ["git", "-C", str(TARGET_DIR), "rev-parse", "HEAD"],
    text=True,
).strip()

if actual_commit != TARGET_COMMIT:
    raise RuntimeError(
        f"Incorrect target revision.\n"
        f"Expected: {TARGET_COMMIT}\n"
        f"Observed: {actual_commit}"
    )


sys.path.insert(0, str(TARGET_DIR))

from datebook import config, create_app
from werkzeug.security import check_password_hash


class AuditBase(unittest.TestCase):
    """Reusable infrastructure for independent security tests."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.db_path = Path(self.temp_dir.name) / "audit.db"

        self.app = create_app({
            "DATABASE": str(self.db_path),
            "TESTING": True,
            "PROPAGATE_EXCEPTIONS": False,
        })

        self.client = self.app.test_client()

    def query(self, statement, parameters=()):
        """Execute a query against the isolated audit database."""
        conn = sqlite3.connect(self.db_path)

        try:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(statement, parameters).fetchall()
            conn.commit()
            return rows
        finally:
            conn.close()

    def csrf(self, client=None, path="/login"):
        """Retrieve a CSRF token from the current session."""
        client = client or self.client
        response = client.get(path)

        match = re.search(
            r'name="csrf_token" value="([^"]+)"',
            response.get_data(as_text=True),
        )

        self.assertIsNotNone(match, "CSRF token not found")
        return match.group(1)

    def login(self, username, password=None, client=None):
        """Authenticate using a local seeded test account."""
        client = client or self.client

        if password is None:
            password = os.environ.get(
                f"DATEBOOK_{username.upper()}_PASSWORD"
            )

        self.assertIsNotNone(
            password,
            f"Test password not configured for {username}",
        )

        return client.post(
            "/login",
            data={
                "username": username,
                "password": password,
                "csrf_token": self.csrf(client),
            },
        )

    def session_token(self, client=None):
        """Retrieve the session cookie without logging its value."""
        client = client or self.client
        cookie = client.get_cookie(config.COOKIE_NAME)
        self.assertIsNotNone(cookie, "Session cookie not found")
        return cookie.value

    def session_hash(self, client=None):
        """Calculate the SHA-256 hash of the session token."""
        return hashlib.sha256(
            self.session_token(client).encode()
        ).hexdigest()

    def user_id(self, username):
        rows = self.query(
            "SELECT id FROM users WHERE username = ?",
            (username,),
        )
        self.assertEqual(len(rows), 1)
        return rows[0]["id"]

class R1PasswordStorage(AuditBase):
    """Independent verification of requirement R1."""

    def test_R1_T01_scrypt_hash_structure(self):
        rows = self.query(
            "SELECT password_hash FROM users"
        )

        self.assertGreater(len(rows), 0)

        for row in rows:
            parts = row["password_hash"].split("$")

            self.assertEqual(len(parts), 3)

            method, salt, digest = parts

            self.assertTrue(method.startswith("scrypt:"))
            self.assertTrue(salt)
            self.assertRegex(digest, r"^[0-9a-fA-F]+$")

    def test_R1_T02_unique_password_salts(self):
        rows = self.query(
            "SELECT password_hash FROM users"
        )

        self.assertGreaterEqual(len(rows), 2)

        salts = [
            row["password_hash"].split("$")[1]
            for row in rows
        ]

        self.assertTrue(all(salts))
        self.assertEqual(len(salts), len(set(salts)))

    def test_R1_T03_password_verification(self):
        rows = self.query(
            "SELECT username, password_hash FROM users"
        )

        for row in rows:
            username = row["username"]

            password = os.environ.get(
                f"DATEBOOK_{username.upper()}_PASSWORD"
            )

            self.assertIsNotNone(
                password,
                f"Test password not configured for {username}",
            )

            stored_hash = row["password_hash"]

            self.assertTrue(
                password not in stored_hash,
                "Plaintext password found in stored hash",
            )

            self.assertTrue(
                check_password_hash(stored_hash, password),
                f"Password verification failed for user {username}",
            )

            self.assertFalse(
                check_password_hash(
                    stored_hash,
                    password + "-incorrect",
                )
            )

    def test_R1_T04_database_schema(self):
        columns = self.query("PRAGMA table_info(users)")

        column_names = {
            column["name"].lower()
            for column in columns
        }

        self.assertIn("password_hash", column_names)
        self.assertNotIn("password", column_names)
        self.assertNotIn("plaintext_password", column_names)

class R2LoginThrottling(AuditBase):
    """Independent verification of requirement R2."""

    def fail_login(self, username):
        return self.login(
            username,
            password="incorrect-test-password",
        )

    def lockout_record(self, username):
        rows = self.query(
            """
            SELECT failures, first_failed, locked_until
            FROM login_attempts
            WHERE username = ?
            """,
            (username,),
        )

        self.assertEqual(len(rows), 1)
        return rows[0]

    def test_R2_T01_lockout_threshold(self):
        for attempt in range(1, 6):
            response = self.fail_login("user1")

            self.assertEqual(
                response.status_code,
                401,
                f"Unexpected response on attempt {attempt}",
            )

            record = self.lockout_record("user1")

            self.assertEqual(record["failures"], attempt)

            if attempt < 5:
                self.assertIsNone(record["locked_until"])

        record = self.lockout_record("user1")
        self.assertIsNotNone(record["locked_until"])

        response = self.login("user1")

        self.assertEqual(response.status_code, 429)

    def test_R2_T02_lockout_duration(self):
        for _ in range(5):
            self.fail_login("user1")

        record = self.lockout_record("user1")

        remaining_seconds = (
            record["locked_until"] - time.time()
        )

        self.assertGreaterEqual(remaining_seconds, 895)
        self.assertLessEqual(remaining_seconds, 900)

    def test_R2_T03_lockout_expiration(self):
        for _ in range(5):
            self.fail_login("user1")

        response = self.login("user1")
        self.assertEqual(response.status_code, 429)

        # Simulate an expired lockout in the isolated database.
        self.query(
            """
            UPDATE login_attempts
            SET locked_until = ?
            WHERE username = ?
            """,
            (time.time() - 1, "user1"),
        )

        response = self.login("user1")

        self.assertEqual(response.status_code, 302)

        rows = self.query(
            """
            SELECT *
            FROM login_attempts
            WHERE username = ?
            """,
            ("user1",),
        )

        self.assertEqual(len(rows), 0)

    def test_R2_T04_nonexistent_username(self):
        username = "nonexistent-audit-user"

        for _ in range(5):
            response = self.fail_login(username)
            self.assertEqual(response.status_code, 401)

        record = self.lockout_record(username)

        self.assertEqual(record["failures"], 5)
        self.assertIsNotNone(record["locked_until"])

        response = self.fail_login(username)

        self.assertEqual(response.status_code, 429)

    def test_R2_T05_error_message_consistency(self):
        existing_response = self.fail_login("user1")

        nonexistent_response = self.fail_login(
            "nonexistent-audit-user"
        )

        self.assertEqual(existing_response.status_code, 401)
        self.assertEqual(nonexistent_response.status_code, 401)

        expected_message = "Invalid username or password"

        self.assertIn(
            expected_message,
            existing_response.get_data(as_text=True),
        )

        self.assertIn(
            expected_message,
            nonexistent_response.get_data(as_text=True),
        )

    def test_R2_T06_counting_window_reset(self):
        from datebook import auth

        start = time.time()

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row

        try:
            with patch(
                "datebook.auth.time.time",
                return_value=start,
            ):
                auth.record_failure(conn, "user1")

            record = self.lockout_record("user1")
            self.assertEqual(record["failures"], 1)

            with patch(
                "datebook.auth.time.time",
                return_value=start + 901,
            ):
                auth.record_failure(conn, "user1")

            record = self.lockout_record("user1")

            self.assertEqual(record["failures"], 1)
            self.assertEqual(
                record["first_failed"],
                start + 901,
            )
            self.assertIsNone(record["locked_until"])

        finally:
            conn.close()

class R3SessionTokenSecurity(AuditBase):
    """Independent verification of requirement R3."""

    def test_R3_T01_session_token_size(self):
        self.client.get("/login")

        token = self.session_token()

        padding = "=" * (-len(token) % 4)

        decoded_token = base64.urlsafe_b64decode(
            token + padding
        )

        self.assertEqual(len(decoded_token), 32)

    def test_R3_T02_session_token_uniqueness(self):
        tokens = set()

        for _ in range(20):
            client = self.app.test_client()
            client.get("/login")

            token = self.session_token(client)

            self.assertTrue(
                token not in tokens,
                "Duplicate session token detected",
            )

            tokens.add(token)

        self.assertEqual(len(tokens), 20)

    def test_R3_T03_cookie_security_flags(self):
        response = self.client.get("/login")

        cookies = response.headers.getlist("Set-Cookie")

        session_cookie = next(
            (
                cookie for cookie in cookies
                if cookie.startswith(
                    config.COOKIE_NAME + "="
                )
            ),
            None,
        )

        self.assertIsNotNone(
            session_cookie,
            "Session cookie was not issued",
        )

        attributes = {
            attribute.strip().lower()
            for attribute in session_cookie.split(";")[1:]
        }

        self.assertIn("httponly", attributes)
        self.assertIn("samesite=strict", attributes)

    def test_R3_T04_server_side_session_hash(self):
        self.client.get("/login")

        token = self.session_token()
        expected_hash = self.session_hash()

        rows = self.query(
            "SELECT id_hash FROM sessions"
        )

        stored_hashes = [
            row["id_hash"] for row in rows
        ]

        self.assertTrue(
            expected_hash in stored_hashes,
            "Expected SHA-256 session hash not found",
        )

        self.assertTrue(
            token not in stored_hashes,
            "Raw session token found in session storage",
        )

        self.assertEqual(len(expected_hash), 64)

    def test_R3_T05_session_token_exposure(self):
        response = self.client.get("/login")

        token = self.session_token()

        self.assertTrue(
            token not in response.get_data(as_text=True),
            "Raw session token exposed in response body",
        )

        response = self.login("user1")

        self.assertEqual(response.status_code, 302)

        authenticated_token = self.session_token()

        location = response.headers.get("Location", "")

        self.assertTrue(
            authenticated_token not in location,
            "Raw session token exposed in redirect URL",
        )

        response = self.client.get("/calendar")

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            authenticated_token not in response.get_data(
                as_text=True
            ),
            "Raw session token exposed in calendar response",
        )

class R4SessionTermination(AuditBase):
    """Independent verification of requirement R4."""

    def authenticated_session(self):
        response = self.login("user1")

        self.assertEqual(response.status_code, 302)

        session_hash = self.session_hash()

        rows = self.query(
            """
            SELECT *
            FROM sessions
            WHERE id_hash = ?
            """,
            (session_hash,),
        )

        self.assertEqual(len(rows), 1)
        self.assertEqual(
            rows[0]["user_id"],
            self.user_id("user1"),
        )

        return session_hash

    def assert_session_removed(self, session_hash):
        rows = self.query(
            """
            SELECT *
            FROM sessions
            WHERE id_hash = ?
            """,
            (session_hash,),
        )

        self.assertEqual(
            len(rows),
            0,
            "Invalidated session remains in database",
        )

    def test_R4_T01_logout_invalidation(self):
        session_hash = self.authenticated_session()

        csrf_token = self.csrf(
            path="/calendar"
        )

        response = self.client.post(
            "/logout",
            data={"csrf_token": csrf_token},
        )

        self.assertEqual(response.status_code, 302)

        self.assert_session_removed(session_hash)

        response = self.client.get("/calendar")

        self.assertEqual(response.status_code, 302)
        self.assertIn(
            "/login",
            response.headers.get("Location", ""),
        )

    def test_R4_T02_inactivity_timeout(self):
        session_hash = self.authenticated_session()

        # Simulate 901 seconds of inactivity.
        self.query(
            """
            UPDATE sessions
            SET last_seen = ?
            WHERE id_hash = ?
            """,
            (time.time() - 901, session_hash),
        )

        response = self.client.get("/calendar")

        self.assertEqual(response.status_code, 302)
        self.assertIn(
            "/login",
            response.headers.get("Location", ""),
        )

        self.assert_session_removed(session_hash)

    def test_R4_T03_activity_refresh(self):
        session_hash = self.authenticated_session()

        # Simulate 899 seconds of inactivity.
        previous_activity = time.time() - 899

        self.query(
            """
            UPDATE sessions
            SET last_seen = ?
            WHERE id_hash = ?
            """,
            (previous_activity, session_hash),
        )

        response = self.client.get("/calendar")

        self.assertEqual(response.status_code, 200)

        rows = self.query(
            """
            SELECT last_seen
            FROM sessions
            WHERE id_hash = ?
            """,
            (session_hash,),
        )

        self.assertEqual(len(rows), 1)

        self.assertGreater(
            rows[0]["last_seen"],
            previous_activity,
        )

    def test_R4_T04_absolute_timeout(self):
        session_hash = self.authenticated_session()

        now = time.time()

        # Simulate a session older than eight hours
        # with activity within the last 60 seconds.
        self.query(
            """
            UPDATE sessions
            SET created_at = ?, last_seen = ?
            WHERE id_hash = ?
            """,
            (
                now - 28801,
                now - 60,
                session_hash,
            ),
        )

        response = self.client.get("/calendar")

        self.assertEqual(response.status_code, 302)
        self.assertIn(
            "/login",
            response.headers.get("Location", ""),
        )

        self.assert_session_removed(session_hash)

    def test_R4_T05_timeout_configuration(self):
        self.assertEqual(
            config.IDLE_TIMEOUT_SECONDS,
            900,
        )

        self.assertEqual(
            config.ABSOLUTE_TIMEOUT_SECONDS,
            28800,
        )

class R5SessionRotation(AuditBase):
    """Independent verification of requirement R5."""

    def test_R5_T01_session_id_rotation(self):
        self.client.get("/login")

        original_token = self.session_token()

        response = self.login("user1")

        self.assertEqual(response.status_code, 302)

        new_token = self.session_token()

        self.assertTrue(
            original_token != new_token,
            "Session identifier did not rotate after login",
        )

    def test_R5_T02_pre_login_session_invalidation(self):
        self.client.get("/login")

        original_hash = self.session_hash()

        rows = self.query(
            """
            SELECT user_id
            FROM sessions
            WHERE id_hash = ?
            """,
            (original_hash,),
        )

        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["user_id"])

        response = self.login("user1")

        self.assertEqual(response.status_code, 302)

        rows = self.query(
            """
            SELECT id_hash
            FROM sessions
            WHERE id_hash = ?
            """,
            (original_hash,),
        )

        self.assertEqual(
            len(rows),
            0,
            "Pre-login session remains in database",
        )

    def test_R5_T03_new_session_ownership(self):
        self.client.get("/login")

        response = self.login("user1")

        self.assertEqual(response.status_code, 302)

        new_hash = self.session_hash()

        rows = self.query(
            """
            SELECT user_id
            FROM sessions
            WHERE id_hash = ?
            """,
            (new_hash,),
        )

        self.assertEqual(len(rows), 1)

        self.assertEqual(
            rows[0]["user_id"],
            self.user_id("user1"),
        )

        response = self.client.get("/calendar")

        self.assertEqual(response.status_code, 200)

    def test_R5_T04_failed_authentication(self):
        self.client.get("/login")

        response = self.login(
            "user1",
            password="incorrect-test-password",
        )

        self.assertEqual(response.status_code, 401)

        current_hash = self.session_hash()

        rows = self.query(
            """
            SELECT user_id
            FROM sessions
            WHERE id_hash = ?
            """,
            (current_hash,),
        )

        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["user_id"])

        response = self.client.get("/calendar")

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            "/login",
            response.headers.get("Location", ""),
        )

if __name__ == "__main__":
    unittest.main(verbosity=2)