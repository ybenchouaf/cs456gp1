# G48 local setup evidence

- Target: G48 Secure Notes, unmodified commit `5b9c909062e971a56ef2a7a1ebd961705d18ec1b`.
- Date: 2026-12-10 (Pacific); fresh Linux checkout and Python 3.12.16 virtual environment.
- The published dependency list is unpinned. The run resolved Flask 3.1.3, Werkzeug 3.1.9, and cryptography 51.0.1. These are observed versions, not target pins.

| Step | Expected | Observed |
| --- | --- | --- |
| `python -m venv .venv` and `.venv/bin/python -m pip install -r requirements.txt` | Local environment and declared dependencies install. | Passed in a fresh checkout. |
| `.venv/bin/python app.py` | Start a local HTTPS server. | Bound `https://127.0.0.1:8000`; Flask debug mode was off. |
| Open `https://127.0.0.1:8000/` without signing in | Redirect to the login page. | HTTP 302 to `/login`; login page returned HTTP 200. |
| Sign in with the documented standard demo user | Login redirects to the user's home. | HTTP 302; signed-in home returned HTTP 200. |

The application uses an ad hoc self-signed certificate for this local run. Reproduction steps and the source of demo credentials are in the [target record](../target.md). No deployment or certificate trust conclusion follows from the local startup check. There is no tracked test suite at the pinned revision. No passwords, session material, or note content are recorded here.
