# Datebook setup verification on Linux

- **Scope:** [Issue #43](https://github.com/ybenchouaf/cs456gp1/issues/43), fresh local setup and ordinary sign-in only.
- **Target:** teamdev's Datebook at `4ba40958dc5db9776700234f611ba0e73f3db9dc`.
- **Run:** December 7, 2026 (Pacific); Linux x86-64, Python 3.12.16, SQLite 3.53.1, Flask 3.1.3, Waitress 3.0.2.
- **Local URL:** `http://127.0.0.1:8080`; application settings at their defaults.

## Setup and observations

Cloned the public repository, checked out the full commit above, and started from
a checkout without `.venv` or `datebook.db`. Ran the target's
`./setup.sh --port 8080` in an isolated process.

The first attempt could not resolve Flask from the package index inside the
isolation environment. Downloading wheels from the declared
`requirements.txt` through the runner's package connection succeeded. The
same setup script then started successfully in a fresh checkout with pip pointed
at the local wheels (`PIP_NO_INDEX=1`, `PIP_FIND_LINKS` set to the wheel
directory). No target files or dependency requirements were changed.

| Check | Observed result |
|---|---|
| Public calendar and sign-in page | `GET /` and `GET /login` returned HTTP 200. |
| First startup | `datebook.db` was created with `user1`, `user2`, and `admin`. The seeded events used December 2026. |
| Standard sign-in | Each documented standard account signed in through the normal form and landed on `/calendar` with HTTP 200. |
| Administrator sign-in | The documented admin account signed in through the normal form and landed on `/admin` with HTTP 200. |

The local server was stopped after verification. No application startup blocker
remained. This run did not exercise Windows or macOS or establish any security
requirement verdict.
