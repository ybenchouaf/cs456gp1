# Mini Project 2 Architecture and Shared Interfaces

## Status

This document defines the working architecture established in Issue #35. The
application scaffold and configuration exist; security and application behavior
below are implementation contracts for Issues #36–#41, not completed features.
Review the [QAS and security requirements](security-requirements.md) before feature
implementation. Interface changes should be agreed with affected component owners.

## Application and Stack

Build **Private Notes**, a small browser application with two standard test users
and one administrator. Each account owns private notes. Administrator authority
permits a separate account-list operation; it does not bypass note ownership.

Use Python 3.11+, Flask, standard-library SQLite, Werkzeug password hashing, and
plain HTML/JavaScript. No separate database service, frontend build system,
replication controller, random crash mechanism, or new cloud deployment is needed.

The existing Mini Project 1 remains in its current directories. Mini Project 2
uses `mp2/`, `docs/mp2/`, `tests/mp2/`, and `audits/mp2/` in the same repository.

## Architecture

```mermaid
flowchart TB
    Browser["Browser / HTTP Client"]
    Routes["Flask Routes and Browser Views"]
    Auth["Authentication and Session Lifecycle"]
    Guard["Session, Ownership, Role and CSRF Checks"]
    DB["SQLite Users, Sessions and Notes"]

    Browser -->|"Loopback HTTP :8000; cookie and CSRF header"| Routes
    Routes -->|"Login, session lookup and logout"| Auth
    Auth -->|"Password hashes and session records"| DB
    Routes -->|"Protected operations"| Guard
    Guard -->|"Queries scoped to current user"| DB
```

Authentication links a validated credential to a server-side session. Every
protected operation resolves that session and checks authority before accessing
data. A hidden browser button is not an authorization boundary.

## Shared Configuration

`mp2/config.py` supplies these defaults without creating files or starting servers:

| Setting | Default |
|---|---|
| Host and port | `127.0.0.1:8000` |
| Runtime directory | `runtime/mp2/` relative to the repository |
| Database | `runtime/mp2/app.sqlite3` |
| Absolute session lifetime | 600 seconds |
| Randomness for each session ID and CSRF token | 32 bytes |
| Session cookie | `mp2_session` |
| Cookie policy | Host-only, `Path=/`, `HttpOnly`, `SameSite=Lax` |
| Secure-cookie flag | False for the loopback HTTP profile |
| CSRF header | `X-CSRF-Token` |
| Maximum request body | 16 KiB |

Use `time.time()` for persisted absolute expiration. An authenticated session is
valid only when `now < expires_at`. Requests never extend the deadline. Inject a
clock or override isolated test records to verify the exact boundary.

The HTTP demonstration does not encrypt traffic. An HTTPS deployment must enable
`COOKIE_SECURE` and supply actual TLS. The Flask development server is for the
local assignment, not a production hosting design.

## Components and Parallel Work

| Module or directory | Responsibility | Issue |
|---|---|---|
| `mp2/__init__.py`, `__main__.py`, `config.py` | App factory, CLI and shared defaults; currently public scaffold routes only | #35 |
| `docs/mp2/security-requirements.md` | Review QAS and R1–R8 before implementation | #36 |
| `mp2/db.py`, `schema.sql` | Request-scoped connections, schema, idempotent initialization and seed data | #37 |
| `mp2/sessions.py`, `auth.py` | Opaque sessions, CSRF, login, rotation, expiration and logout | #38 |
| `mp2/authorization.py`, `notes.py`, `admin.py` | Authentication/role guards and scoped protected operations | #39 |
| `mp2/templates/`, `static/` | Minimal browser workflows using the agreed API | #40 |
| `tests/mp2/` | Requirement verification and fresh-setup checks | #41 |
| Final specifications PDF | Reconcile actual implementation, tests and assignment requirements | #42 |
| `audits/mp2/` | Assigned-team assessment and reproduction evidence | #43–#46 |

The baseline review gates feature implementation. Storage, sessions, protected
operations and UI can then be developed in parallel against these interfaces.
Integration tests wait for their actual implementations. Only #35 is assigned;
the team will claim the remaining work asynchronously in Teams.

## Data Model

The following tables are planned in `mp2/schema.sql`:

| Table | Columns and constraints |
|---|---|
| `users` | `id INTEGER PRIMARY KEY`, `username TEXT UNIQUE NOT NULL`, `password_hash TEXT NOT NULL`, `role TEXT NOT NULL CHECK(role IN ('user','admin'))` |
| `sessions` | `session_hash TEXT PRIMARY KEY`, nullable `user_id` foreign key to users, `csrf_token TEXT NOT NULL`, `created_at REAL NOT NULL`, `expires_at REAL NOT NULL` |
| `notes` | `id INTEGER PRIMARY KEY`, `owner_id INTEGER NOT NULL` foreign key to users, `title TEXT NOT NULL`, `body TEXT NOT NULL`, `created_at REAL NOT NULL`, `updated_at REAL NOT NULL` |

Use a request-scoped SQLite connection, `sqlite3.Row`, parameterized statements,
and `PRAGMA foreign_keys = ON` on every connection. Commit mutations explicitly;
roll back failed transactions. Never share a connection across request threads.

Seed passwords with `generate_password_hash(..., method="scrypt")`; authenticate
with `check_password_hash`. Create distinct notes for `user1` and `user2` so IDOR
tests have known ownership. Normal initialization must not reset existing data.

The raw cookie ID is generated with `secrets.token_urlsafe(32)`. Only its SHA-256
digest is stored as `session_hash`. Generate CSRF tokens independently. Anonymous
sessions have `user_id = NULL`; authentication is never inferred from possession
of an anonymous session. Read the user's current role from `users`, not from
client-submitted fields or a signed browser payload.

## Session Lifecycle

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as Flask App
    participant D as SQLite
    B->>A: GET /api/session
    A->>D: Resolve cookie or create anonymous session
    A-->>B: Session cookie plus separate CSRF token in JSON
    B->>A: POST /api/login with credentials and CSRF header
    A->>D: Verify password; atomically replace old session
    A-->>B: Fresh cookie, user metadata and fresh CSRF token
    B->>A: Protected request with cookie and CSRF for mutations
    A->>D: Resolve identity; check expiration and authority
    A-->>B: Authorized result or explicit rejection
    B->>A: POST /api/logout with cookie and CSRF header
    A->>D: Revoke session record
    A-->>B: Clear cookie; 204
```

`GET /api/session` may create an anonymous session and disclose its separate CSRF
token to a same-origin client. It never returns the session ID. A valid existing
session is reused without extending expiration. An absent or invalid cookie may
receive a new anonymous session, which grants no protected authority.

On successful login, invalidate the previous anonymous or authenticated session
and create the replacement within one transaction before returning success. A
failed login does not create authenticated state. Logout revokes the server row
before clearing the cookie. Copied cookies must fail after revocation or expiry.

Do not use Flask's built-in signed client-side `session` as the session store.
Custom cookies require explicit flags in `response.set_cookie(...)`; Flask cookie
configuration keys do not automatically configure a custom cookie. Clear it with
the same name and path and omit `Domain` for host-only behavior.

## Python Interfaces

These are planned shared interfaces; implementations may refine return types
together before coding. Use Flask `current_app` for configuration and `g` for
request-local state, keeping application instances and test databases isolated.

| Interface | Contract |
|---|---|
| `create_app(test_config=None)` | Return a configured Flask app; no server or database initialization on import |
| `db.get_db()` / `db.close_db(error=None)` | Open/reuse and close a request-scoped connection |
| `db.init_db()` / `db.seed_demo_data()` | Initialize and seed idempotently; explicit reset is separate |
| `sessions.resolve_session(raw_token, now=None)` | Return a valid session row or None; expired/unknown tokens grant no authority |
| `sessions.create_session(user_id=None, now=None)` | Return raw ID plus session record; persist only the digest |
| `sessions.rotate_session(raw_token, user_id, now=None)` | Atomically retire old record and return replacement raw ID and record |
| `sessions.revoke_session(raw_token)` | Remove the server record |
| `sessions.require_csrf` | Decorator: compare header to resolved session token with `secrets.compare_digest`; reject with 403 |
| `authorization.require_user` | Decorator: require valid authenticated session, set `g.session` and `g.user`, otherwise 401 |
| `authorization.require_admin` | Require authenticated user, then role admin; otherwise 401/403 |

Successful guards run before note queries. For protected mutations check
authentication, CSRF, input, then ownership. For login require a valid anonymous
or authenticated session and its CSRF token, then validate input and credentials.
This makes rejection codes deterministic; tests of one control must satisfy the
other prerequisites. All request-time role/owner decisions are server-side.

## HTTP Interfaces

Only `/` and `/health` exist in the foundation. The JSON API below is planned.

| Method and route | Request and authority | Success |
|---|---|---|
| `GET /` | Public browser entry point | 200 HTML |
| `GET /health` | Public diagnostic; foundation returns stage=foundation | 200 JSON |
| `GET /api/session` | Public; resolve/create anonymous session as needed | 200 `{user, csrf_token}` and cookie when created |
| `POST /api/login` | `{username, password}`, current session and CSRF | 200 `{user, csrf_token}` plus rotated cookie |
| `POST /api/logout` | Authenticated session and CSRF | 204; clear cookie |
| `GET /api/notes` | Authenticated account | 200 `{notes: [...]}` scoped to self |
| `POST /api/notes` | `{title, body}`, authenticated account and CSRF | 201 `{note: ...}`; owner from session |
| `GET /api/notes/<int:note_id>` | Authenticated owner | 200 `{note: ...}` |
| `PATCH /api/notes/<int:note_id>` | `{title, body}`, authenticated owner and CSRF | 200 `{note: ...}` |
| `DELETE /api/notes/<int:note_id>` | Authenticated owner and CSRF | 204 |
| `GET /api/admin/users` | Authenticated administrator | 200 `{users: [{id, username, role}]}` |

User metadata is `{id, username, role}` or null for anonymous. Notes contain
`id`, `title`, `body`, `created_at`, and `updated_at`. Timestamps are Unix seconds.
Create and update require both title and body: a trimmed title of 1–120
characters and a string body of at most 4000 characters. Reject unexpected
identity/owner/role fields with 400. Add no owner-transfer or role-change endpoint.

Errors use `{error: "..."}`. Return 400 for malformed JSON/object/fields, 401 for
missing/expired/revoked authentication or invalid credentials, 403 for failed
CSRF/admin authority, 404 for missing or inaccessible individual notes, and 413
for the configured request-size limit. Use a generic invalid-credentials message.
Session secrets and password hashes must not appear in responses or logs.

Use same-origin requests with no permissive CORS configuration. Protect every
state-changing API endpoint, including login and logout, with CSRF; SameSite is
an additional defense. Malformed or non-ASCII CSRF header values must receive
403 rather than causing a constant-time comparison exception. Return `Cache-Control: no-store` for sensitive responses.
Render notes with escaped templates or `textContent`, not raw HTML insertion.

## Setup, Testing and Scope

Use the [README](README.md) for working scaffold commands, planned seed credentials,
and implementation status. Tests override `DATABASE` with temporary paths. Keep
runtime databases ignored. Verify imports do not start a service or create data.

Acceptance tests V1–V8 in the [security baseline](security-requirements.md) must be
implemented and observed before claiming the application meets its requirements.
Fresh-checkout Windows/macOS/Linux checks are tracked in #41; a portable script
is not itself proof that every platform has been tested.

This is a single local educational application. Password registration/reset,
email, MFA, federation, production hosting/TLS provisioning, multi-node failover,
and broad penetration-test coverage are outside this baseline. Login rate
limiting is not specified by R1–R8; evaluate this and other omissions honestly
during review instead of claiming comprehensive protection.
