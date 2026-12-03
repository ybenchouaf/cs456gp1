# Mini Project 2: Secure Session Management

## Status

The foundation, security baseline review, and SQLite storage/seed data from
Issues #35–#37 are merged. This change implements [Issue #38](https://github.com/ybenchouaf/cs456gp1/issues/38):
login, opaque server-side sessions, CSRF validation, expiration, and logout.
Protected note/administrator operations (#39) and the browser interface (#40)
remain **planned**.

Use the [security baseline](security-requirements.md) and [shared interfaces](design.md)
for the implementation contracts. Full requirement and cross-platform
verification remains tracked in #41; a health check is not evidence that all
R1–R8 are implemented or verified.

**Course:** CS 456, Modern Cybersecurity

**Assignment:** Mini Group Project 2, Parts 1 and 2

**Team:** ByteForce

**Team Members:** Youssef Benchouaf, Mark Robinson, Jane Rassadina, Nadya Radaeva

## Overview

Private Notes is a small web application under construction. Authentication and
server-side sessions are available; the planned protected workflows let standard
users manage only their own notes and administrators access a separate protected
account-list operation.

Part 1 builds and specifies the application. Part 2 audits the instructor-assigned
team's application, rather than presenting an assessment of our own code as the
required external audit.

## Project Parts

- [Architecture, diagram and shared interfaces](design.md).
- [Draft QAS and eight security requirements](security-requirements.md).
- [Assigned-team audit plan and evidence templates](audit-plan.md).
- [Deliverables, discussion posts and submission checklist](submission-checklist.md).
- [Implementation and audit issue map](work-plan.md).

The root scripts and `part2/` package remain Mini Project 1. The new package is
`mp2/`; all commands below start from the repository root.

## Installation and Execution

Requires Python 3.11 or newer, an available local port 8000, and Internet access
for the initial dependency installation. SQLite is provided by Python; no
database server or Docker is required.

From the repository root on Windows PowerShell:

```powershell
python setup_mp2.py
```

On macOS, including Apple Silicon, or Linux:

```bash
python3 setup_mp2.py
```

The script creates a dedicated `.venv-mp2/`, installs the existing root
`requirements.txt`, initializes/seeds an empty database, and starts MP2 at
**http://127.0.0.1:8000**. The landing page remains a foundation page until #40
adds the browser interface. Stop the server with Ctrl+C. Existing virtual
environments and database contents are preserved.

For setup and an in-process check without starting a server:

```bash
python setup_mp2.py --check
```

Use `python3` on systems where that is the Python 3 command. Expected final output:

```json
{"project": "mp2", "stage": "foundation", "status": "ok"}
```

To install without running, use `python setup_mp2.py --no-run`. After the initial
installation, add `--skip-install` to reuse the environment without contacting pip.

### Direct Commands

Virtual-environment activation is optional. These commands work line by line.

Windows PowerShell:

```powershell
.\.venv-mp2\Scripts\python.exe -m mp2
.\.venv-mp2\Scripts\python.exe -m mp2 --port 8001
Invoke-RestMethod http://127.0.0.1:8000/health
```

macOS/Linux:

```bash
./.venv-mp2/bin/python -m mp2
./.venv-mp2/bin/python -m mp2 --port 8001
curl http://127.0.0.1:8000/health
```

Run only one server command at a time; send the health request from another
terminal. `--database PATH` selects the SQLite file used by startup and database
commands; relative paths resolve from the current working directory. The health
response retains `stage: "foundation"` for compatibility and is not an
application-wide security/readiness verdict.

### Database Initialization and Reset

Normal startup initializes missing tables and seeds accounts and notes when the
users table is empty. To initialize without starting the server, use the MP2
virtual-environment interpreter with:

```bash
python -m mp2 --init-db
python -m mp2 --database runtime/mp2/local-demo.sqlite3 --init-db
```

Use the direct interpreter paths above when the environment is not activated.
Initialization preserves existing accounts and data. It does not restore deleted
seed accounts in a nonempty users table.

**Stop the application before resetting.** An explicit reset deletes and
recreates only the configured database, including its notes and sessions:

```bash
python -m mp2 --reset-db
```

If using an override, pass the same `--database PATH` when resetting and starting
the application. Reset is destructive; do not point it at another project's
database.

## Test Accounts and Authentication Workflow

These local demonstration accounts are seeded into an empty database by #37 and
can authenticate through the JSON API provided by #38:

| Username | Local demonstration password | Role |
|---|---|---|
| `user1` | `User1-demo!2026` | Standard user |
| `user2` | `User2-demo!2026` | Standard user |
| `admin` | `Admin-demo!2026` | Administrator |

An HTTP client must preserve cookies between these requests:

1. `GET /api/session` obtains an anonymous session and its separate CSRF token.
2. `POST /api/login` sends exactly `{username, password}` as JSON with the current
   `X-CSRF-Token` header. Success rotates the cookie and returns public user
   metadata and a **new CSRF token**.
3. `GET /api/session` reports the current public user metadata and CSRF token.
4. `POST /api/logout` sends the authenticated cookie and its current CSRF token;
   success returns 204 and clears the cookie.

The server keeps session state in SQLite and stores a digest of the cookie
identifier. Absolute session expiration is 600 seconds and is not extended by
requests. Cookie values, passwords, and CSRF tokens should not be logged.

The login endpoint returns 403 for a missing/invalid session or CSRF token, 400
for malformed credential JSON/fields, and 401 for invalid credentials. Logout
returns 401 without valid authentication and 403 for failed CSRF after
authentication. Exact response contracts and guard order are in
[the design](design.md).

Note listing/modification, ownership checks, the administrator operation, and the
browser workflow are pending #39/#40. API login does not establish that those
protected operations are implemented.

## Testing

MP2 checks:

Windows PowerShell:

```powershell
.\.venv-mp2\Scripts\python.exe -m pytest tests/mp2 -q
```

macOS/Linux:

```bash
./.venv-mp2/bin/python -m pytest tests/mp2 -q
```

Run the existing full suite with the same interpreter and `-m pytest -q` after
stopping demonstration processes. The older tests use their own ports and may
run recovery processes. Checks cover the foundation and implemented storage and
authentication/session components. Full integration checks for V1–V8 and fresh
setup on supported operating systems remain tracked in #41; this document does
not claim those broader checks have passed.

## Runtime Files

`runtime/mp2/` and `.venv-mp2/` are ignored. Database state includes local
users, session digests/CSRF tokens, and notes. Do not commit runtime databases,
cookies, session tokens, private notes, or real credentials.

## Scope and Limitations

The application runs only on loopback with debug/reloader disabled. Local HTTP
does not encrypt traffic and uses `COOKIE_SECURE = False`. Session cookies carry
`Secure` when that configuration is enabled or the actual request uses HTTPS.
Actual TLS is still required for an HTTPS deployment; a cookie flag does not
provide encryption. Flask's development server is for the local assignment.

The setup script has Windows and POSIX paths, but actual platform verification
must be recorded separately. The requirements document explicitly distinguishes
proposed controls from implemented and verified behavior.

## Deliverables

Part 1 requires runnable source, documented portable setup/seeded accounts, and a
specifications PDF containing the team name, full names, 2+ complete QAS tables,
4–8 requirements with enforcement mapping, and the public repository link. The
final file will be `docs/mp2/specifications.pdf` under Issue #42.

Part 2 requires at least four target-requirement verifications, at least three
detailed attack cases, at least two recommendations, and public reproduction
material linked from the audit PDF. See the [audit plan](audit-plan.md).

The same person must handle each part's document submission and corresponding
discussion post. Neither brief requires an individual reflection. The video
requirement remains pending clarification; if required, the announcement specifies
unlisted YouTube links. Do not assume the earlier project's three-minute limit.
