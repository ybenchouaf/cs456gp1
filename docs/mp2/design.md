# Mini Project 2 Architecture and Shared Interfaces

## Status

This document defines the architecture established in Issue #35 and reviewed in
Issue #36. SQLite storage and seed data (#37) are merged. This change introduces
the authentication and server-side session component for
[Issue #38](https://github.com/ybenchouaf/cs456gp1/issues/38).

Protected note/administrator operations (#39), browser workflows (#40), and
full integration/portability verification (#41) remain pending. The sections
below distinguish implemented interfaces from planned components. Use the
[QAS and security requirements](security-requirements.md) for the security
contracts; agree interface changes with affected component owners.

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

The HTTP demonstration does not encrypt traffic. The session component adds
`Secure` when `COOKIE_SECURE` is enabled or the request actually uses HTTPS.
An HTTPS deployment still needs actual TLS and should enable `COOKIE_SECURE`.
The Flask development server is for the local assignment, not production hosting.

## Components and Parallel Work

| Module or directory | Responsibility | Issue |
|---|---|---|
| `mp2/__init__.py`, `__main__.py`, `config.py` | App factory, CLI and shared defaults; auth blueprint is registered by #38 | #35 |
| `docs/mp2/security-requirements.md` | Reviewed QAS and R1–R8 baseline | #36 |
| `mp2/db.py`, `schema.sql` | Implemented request-scoped connections, schema, idempotent initialization and seed data | #37 |
| `mp2/sessions.py`, `auth.py` | Implemented opaque sessions, CSRF, login, rotation, expiration and logout | #38 |
| `mp2/authorization.py`, `notes.py`, `admin.py` | Planned authentication/role guards and scoped protected operations | #39 |
| `mp2/templates/`, `static/` | Planned browser workflows using the agreed API | #40 |
| `tests/mp2/` | Component checks plus pending full requirement/fresh-setup verification | #41 |
| Final specifications PDF | Reconcile actual implementation, tests and assignment requirements | #42 |
| `audits/mp2/` | Assigned-team assessment and reproduction evidence | #43–#46 |

The baseline review is complete. Protected operations and UI can use the storage
and session interfaces below. Full integration checks wait for their actual
implementations; remaining task ownership is coordinated in GitHub and Teams.

## Data Model

The following tables are implemented in `mp2/schema.sql` through #37:

| Table | Columns and constraints |
|---|---|
| `users` | `id INTEGER PRIMARY KEY`, `username TEXT UNIQUE NOT NULL`, `password_hash TEXT NOT NULL`, `role TEXT NOT NULL CHECK(role IN ('user','admin'))` |
| `sessions` | `session_hash TEXT PRIMARY KEY`, nullable `user_id` foreign key to users, `csrf_token TEXT NOT NULL`, `created_at REAL NOT NULL`, `expires_at REAL NOT NULL` |
| `notes` | `id INTEGER PRIMARY KEY`, `owner_id INTEGER NOT NULL` foreign key to users, `title TEXT NOT NULL`, `body TEXT NOT NULL`, `created_at REAL NOT NULL`, `updated_at REAL NOT NULL` |

Use a request-scoped SQLite connection, `sqlite3.Row`, parameterized statements,
and `PRAGMA foreign_keys = ON` on every connection. Commit mutations explicitly;
roll back failed transactions. Never share a connection across request threads.

Seed passwords use `generate_password_hash(..., method="scrypt")`; authentication
uses `check_password_hash`. Seed data contains distinct notes for `user1` and
`user2`, giving ownership tests known fixtures. Normal startup and `--init-db`
create missing tables and seed an empty users table without replacing existing
data. `--database PATH` selects the configured file. Stop the application before
using the destructive `--reset-db`, which removes and recreates that file only.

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

Storage and session interfaces below are implemented; the authorization guards
are contracts for #39. Use Flask `current_app` for configuration and `g` for
request-local state, keeping application instances and test databases isolated.

| Interface | Contract |
|---|---|
| `create_app(test_config=None)` | Return a configured Flask app; no server or database initialization on import |
| `db.get_db()` / `db.close_db(error=None)` | Open/reuse and close a request-scoped connection |
| `db.init_db()` / `db.seed_demo_data()` | Initialize and seed idempotently; explicit reset is separate |
| `sessions.resolve_session(raw_token, now=None)` | Return a valid session row or None; expired/unknown tokens grant no authority |
| `sessions.current_session()` | Resolve the current request's raw session cookie through the server-side resolver; return a valid row or None |
| `sessions.session_user(row)` | Return public user metadata `{id, username, role}` or None; never expose a password hash or session secret |
| `sessions.create_session(user_id=None, now=None)` | Return raw ID plus session record; persist only the digest |
| `sessions.rotate_session(raw_token, user_id, now=None)` | Atomically retire a valid predecessor and return replacement raw ID and record; return None if the predecessor is no longer valid |
| `sessions.revoke_session(raw_token)` | Remove the server record |
| `sessions.require_csrf` | Decorator: validate the current session and compare its CSRF token with the header; reject with 403 and expose the validated row as `g.session` |
| `authorization.require_user` (planned) | Require a valid authenticated session, set `g.session` and public `g.user`, otherwise 401 |
| `authorization.require_admin` (planned) | Require authenticated user, then role admin; otherwise 401/403 |

Successful guards run before note queries. For protected mutations, #39 must run
`require_user` before `require_csrf`, followed by input and ownership checks.
The CSRF decorator composes with that authenticated guard and leaves the
validated session in `g.session`. Derive identity/role from the stored user via
`session_user(row)`, never from request fields.

Login first requires a valid anonymous or authenticated session and its CSRF
token (otherwise 403), then validates the exact credential fields (400), then
checks credentials (401). If the predecessor becomes invalid before rotation,
reject login rather than creating authority from the stale cookie. Logout first
requires authentication (401), then validates CSRF (403), and on success revokes
the row and clears the cookie (204). Tests of one control must satisfy the other
prerequisites.

## HTTP Interfaces

The public foundation routes and session/login/logout API below are available.
The landing page is not the #40 browser interface. Note and administrator routes
remain planned for #39.

| Method and route | Request and authority | Success |
|---|---|---|
| `GET /` | Public browser entry point | 200 HTML |
| `GET /health` | Public diagnostic; retains `stage: "foundation"`, not a security-compliance verdict | 200 JSON |
| `GET /api/session` | Public; resolve/create anonymous session as needed | 200 `{user, csrf_token}` and cookie when created |
| `POST /api/login` | `{username, password}`, current session and CSRF | 200 `{user, csrf_token}` plus rotated cookie |
| `POST /api/logout` | Authenticated session and CSRF | 204; clear cookie |
| `GET /api/notes` (planned) | Authenticated account | 200 `{notes: [...]}` scoped to self |
| `POST /api/notes` (planned) | `{title, body}`, authenticated account and CSRF | 201 `{note: ...}`; owner from session |
| `GET /api/notes/<int:note_id>` (planned) | Authenticated owner | 200 `{note: ...}` |
| `PATCH /api/notes/<int:note_id>` (planned) | `{title, body}`, authenticated owner and CSRF | 200 `{note: ...}` |
| `DELETE /api/notes/<int:note_id>` (planned) | Authenticated owner and CSRF | 204 |
| `GET /api/admin/users` (planned) | Authenticated administrator | 200 `{users: [{id, username, role}]}` |

Login accepts a JSON object containing exactly the string fields `username` and
`password`; malformed or additional fields receive 400 after valid CSRF.
Session and login responses contain exactly the public `user` value and
`csrf_token`, never the raw cookie identifier.

User metadata is `{id, username, role}` or null for anonymous. Planned notes contain
`id`, `title`, `body`, `created_at`, and `updated_at`. Timestamps are Unix seconds.
Create and update require both title and body: a trimmed title of 1–120
characters and a string body of at most 4000 characters. Reject unexpected
identity/owner/role fields with 400. Add no owner-transfer or role-change endpoint.

Errors use `{error: "..."}`. Login's missing/invalid session or CSRF token receives
403; malformed credential data receives 400 and invalid credentials receive
401. Logout and the planned protected routes require authentication first (401).
The planned operations use 403 for failed CSRF/admin authority and 404 for
missing or inaccessible individual notes. The configured request-size limit
uses 413. Use a generic invalid-credentials message. Session secrets and password
hashes must not appear in responses or logs.

Use same-origin requests with no permissive CORS configuration. Protect every
state-changing API endpoint, including login and logout, with CSRF; SameSite is
an additional defense. Malformed or non-ASCII CSRF header values must receive
403 rather than causing a constant-time comparison exception. Return `Cache-Control: no-store` for sensitive responses.
Render notes with escaped templates or `textContent`, not raw HTML insertion.

## Setup, Testing and Scope

Use the [README](README.md) for startup/database commands, working seed credentials,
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
