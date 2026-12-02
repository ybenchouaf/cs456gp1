# Mini Project 2: Secure Session Management

## Status

The repository and architecture foundation is implemented in Issue #35. It
contains a runnable Flask scaffold, shared configuration, portable setup script,
and draft QAS/requirements. Login, server-side sessions, seeded accounts, note
operations, and administrator access are **planned**, not implemented here.

Review Issue #36 and the [security baseline](security-requirements.md) before
implementing features. A successful scaffold check does not verify R1–R8.

**Course:** CS 456, Modern Cybersecurity

**Assignment:** Mini Group Project 2, Parts 1 and 2

**Team:** ByteForce

**Team Members:** Youssef Benchouaf, Mark Robinson, Jane Rassadina, Nadya Radaeva

## Overview

Private Notes is a small planned web application demonstrating how authentication
and server-side sessions enforce ownership and administrator boundaries. A
standard user manages only their own notes; an administrator can access a
separate protected account-list operation.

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
for the initial dependency installation. SQLite is provided by Python when the
storage implementation is added; no database server or Docker is required.

From the repository root on Windows PowerShell:

```powershell
python setup_mp2.py
```

On macOS, including Apple Silicon, or Linux:

```bash
python3 setup_mp2.py
```

The script creates a dedicated `.venv-mp2/`, installs the existing root
`requirements.txt`, and starts the scaffold at **http://127.0.0.1:8000**.
The page explicitly identifies the incomplete foundation. Stop it with Ctrl+C.
Existing virtual environments are not overwritten.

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
terminal. `--database PATH` reserves an override for integration tests; the
foundation does not initialize or open SQLite.

## Planned Test Accounts and Client Workflows

These are the agreed seed credentials for Issue #37, **not working logins yet**:

| Username | Local demonstration password | Role |
|---|---|---|
| `user1` | `User1-demo!2026` | Standard user |
| `user2` | `User2-demo!2026` | Standard user |
| `admin` | `Admin-demo!2026` | Administrator |

The planned initialization command is `python -m mp2 --init-db`. It becomes
available through #37; it is not a current command. Initialization must preserve
existing data. An explicit, documented reset may remove only the configured MP2
database. Do not delete the existing project's runtime data.

The final browser workflow will obtain an anonymous session/CSRF token, log in,
list and modify the current user's notes, and log out. A copied cookie must lose
authority after logout/expiration; another account's notes remain inaccessible.
The administrator's separate operation lists account metadata without secrets.
Exact JSON routes, status codes, and guard order are in [the design](design.md).

## Testing

Foundation checks:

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
run recovery processes. Foundation tests cover configuration isolation, public
scaffold identity, and the side-effect-free CLI check. Security tests for V1–V8
remain tracked in #41; no security pass results are claimed by this setup PR.

## Runtime Files

`runtime/mp2/` and `.venv-mp2/` are ignored. Planned database state includes local
users, session digests/CSRF tokens, and notes. Do not commit runtime databases,
cookies, session tokens, private notes, or real credentials.

## Scope and Limitations

The scaffold runs only on loopback with debug/reloader disabled. Local HTTP does
not encrypt traffic and uses `COOKIE_SECURE = False`. Actual HTTPS plus Secure
cookies is required for an HTTPS deployment. Flask's development server is for
the local assignment.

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
