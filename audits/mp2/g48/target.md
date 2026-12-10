# G48 Secure Notes target and setup

## Target record

| Field | Recorded value |
| --- | --- |
| Auditing team | ByteForce: Youssef Benchouaf, Mark Robinson, Jane Rassadina, Nadya Radaeva |
| Defending team | G48: Benjamin Mooneyham, Matthew Leman, Tyler Short, Victor Troncoso |
| Application | Secure Notes |
| Repository | [CS-456-Project-Team/MP2.1](https://github.com/CS-456-Project-Team/MP2.1) |
| Target commit | [`5b9c909062e971a56ef2a7a1ebd961705d18ec1b`](https://github.com/CS-456-Project-Team/MP2.1/commit/5b9c909062e971a56ef2a7a1ebd961705d18ec1b) |
| Identity and specification | [Submitted G48 PDF](https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/CS456%20MP2.1_ans.pdf) identifies both G48 and this repository. |
| Setup and demo accounts | [Target README](https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/README.md#accounts): `user1` and `user2` (standard), `admin` (administrator). |
| Runtime scope | Local Flask process at `https://127.0.0.1:8000`; demo HTTPS uses an ad hoc certificate. |
| Setup evidence | [Linux setup record](evidence/setup-linux.md) |

The G48 audit is distinct from the completed TeamDev Datebook audit. The two applications and their evidence have separate records.

## Reproduce the environment

Clone into a directory outside the ByteForce checkout. On Linux or macOS:

```sh
git clone https://github.com/CS-456-Project-Team/MP2.1.git g48-secure-notes
cd g48-secure-notes
git checkout --detach 5b9c909062e971a56ef2a7a1ebd961705d18ec1b
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

On Windows PowerShell, use `.\.venv\Scripts\python.exe` for the last two commands and `python` or `py` to create the environment. This audit verified Linux. Use the README's seeded accounts only with the disposable local instance. Stop the server with Ctrl+C. Sessions and changes to notes are process-local. A fresh process restores seeded state. Treat the ad hoc certificate as a local demo fixture; it does not verify public TLS deployment.

## Requirement inventory

These rows summarize the submitted PDF. They identify review surfaces; they are not verdicts.

| ID | G48 requirement | Source surface |
| --- | --- | --- |
| SR1 | Only a valid username and password result in an authenticated session. | [`login`](https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L175-L202) |
| SR2 | Generate a 256-bit random session identifier; store its hash server-side. | [`hash_session_id` and `create_session`](https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L36-L57) |
| SR3 | On successful login, remove the session record for the identifier presented by the browser and issue a new one. | [`create_session`](https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L40-L57) |
| SR4 | Use local HTTPS and set `Secure`, `HttpOnly`, and `SameSite=Strict`. | [Cookie settings](https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L185-L200), [HTTPS startup](https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L368-L370) |
| SR5 | Expire idle sessions after 15 minutes and redirect unauthenticated requests away from protected routes. | [`get_current_session`](https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L61-L87), [notes guard](https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L251-L259) |
| SR6 | On logout, remove the server session record and clear the cookie. | [`logout`](https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L221-L249) |
