# MP2 Part 2: Datebook target and setup

This is ByteForce's setup handoff for [issue #43](https://github.com/ybenchouaf/cs456gp1/issues/43). This record describes the completed **TeamDev Datebook** audit. The assigned **G48 Secure Notes** audit is tracked [separately](g48/README.md).

| Field | Recorded value |
|---|---|
| Defending team | teamdev |
| Repository | [landonholl/cs456-calendar-webapp](https://github.com/landonholl/cs456-calendar-webapp) |
| Target commit | [`4ba40958dc5db9776700234f611ba0e73f3db9dc`](https://github.com/landonholl/cs456-calendar-webapp/commit/4ba40958dc5db9776700234f611ba0e73f3db9dc) |
| Specifications | [Submitted PDF](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/SPECIFICATIONS.pdf) and [Markdown specification](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/SPECIFICATIONS.md) at the pinned commit |
| Setup source | [Target README](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/README.md) |
| Local URL | `http://127.0.0.1:8080` |
| Seeded accounts | `user1`, `user2` (standard users); `admin` (administrator). Use the demo passwords in the pinned README. |

## Reproduce the environment

Clone Datebook into its own directory, outside the ByteForce checkout. The
README requires Python 3.9 or newer. The setup script creates `.venv`, installs
Flask and Waitress, and starts a local server. The app creates `datebook.db` and
seeds accounts and calendar events on first startup. The seed calendar uses the
runner's current month; record that month in any evidence that uses the seed events.

**Windows PowerShell** (from a parent directory such as `C:\dev`):

```powershell
git clone https://github.com/landonholl/cs456-calendar-webapp.git
Set-Location cs456-calendar-webapp
git switch --detach 4ba40958dc5db9776700234f611ba0e73f3db9dc
git rev-parse HEAD
.\setup.bat --port 8080
```

**macOS or Linux** (from a parent directory):

```bash
git clone https://github.com/landonholl/cs456-calendar-webapp.git
cd cs456-calendar-webapp
git switch --detach 4ba40958dc5db9776700234f611ba0e73f3db9dc
git rev-parse HEAD
./setup.sh --port 8080
```

Use `sh setup.sh --port 8080` if the shell script is not executable. On
PowerShell, use the explicit `.\setup.bat` path. Port 8080 leaves ByteForce's
default port 8000 free. Start from a clean checkout and leave any application
environment overrides unset so that the initial run uses the target's defaults.

Open the local URL. The public calendar should load, both standard accounts
should land on their calendar after signing in, and the administrator account
should land on its admin page. Stop the server with Ctrl+C. For a clean baseline,
use a fresh checkout instead of resetting a database that contains evidence.

See the [Linux setup record](evidence/setup-linux.md) for the observed environment
and results. Windows and macOS commands above are from the target's setup
instructions and were not run as part of #43.

## Declared requirements

These are the defending team's claims. Use its pinned specification for exact
wording when completing the Part 2 compliance matrix.

| ID | Declared requirement area | Files named by the target |
|---|---|---|
| R1 | Salted scrypt password storage | `datebook/db.py`, `datebook/auth.py` |
| R2 | Login throttling and consistent lockout handling | `datebook/auth.py` |
| R3 | Random session IDs, cookie flags, and hashed session storage | `datebook/sessions.py`, `datebook/__init__.py` |
| R4 | Sign-out revocation, idle timeout, and absolute expiration | `datebook/sessions.py`, `datebook/__init__.py` |
| R5 | Session rotation and retirement of the prior session at sign-in | `datebook/__init__.py`, `datebook/sessions.py` |
| R6 | Private event ownership | `datebook/__init__.py` |
| R7 | Server-side administrator authorization | `datebook/__init__.py` |
| R8 | CSRF validation for state changes | `datebook/__init__.py` |

## Handoff

Use this commit for #44 and #45, and include the full SHA with any evidence in
`audits/mp2/evidence/`. #46 uses the same revision in the final report. Use the
course team name in the discussion title: **teamdev, audited by ByteForce**.

The setup check does not assign a security verdict. Keep raw credentials,
cookies, tokens, and generated databases out of the ByteForce repository.
