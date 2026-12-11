# G48 Secure Notes: requirement verification

| Audit field | Recorded value |
| --- | --- |
| Defending team | G48 (Secure Notes) |
| Auditing team | ByteForce |
| Requirements | [Submitted specifications, page 2][spec] |
| Tested revision | [`5b9c909062e971a56ef2a7a1ebd961705d18ec1b`][revision] |
| Runtime | Linux, Python 3.12.16, Flask 3.1.3, Werkzeug 3.1.9, cryptography 51.0.1 |

## Scope and method

All six requirements were inspected at the pinned revision. Runtime checks used
ordinary sign-in, note viewing and editing, sign-out, and administrator navigation
on the documented HTTPS loopback server. The reviewer inspected the resulting
cookie attributes without recording cookie values or form tokens. G48 does not
ship an automated test suite at this revision. A source finding describes how
this revision implements a control; it does not establish a runtime result for
scenarios that were not exercised.

## Compliance matrix

| ID | Expected behavior | Implementation evidence | Runtime observation and coverage | Verdict |
| --- | --- | --- | --- | --- |
| SR1 | Create a session only when the supplied username and password are valid. | The login handler creates a session inside the successful username and password check; its other branch returns 401 without creating a session. [Login][login] | Valid standard and admin credentials reached their authenticated home pages. The invalid credential branch was inspected in source. | Partial runtime |
| SR2 | Generate a new 256-bit random session identifier and store its hash. | `secrets.token_hex(32)` generates the cookie value; `hash_token()` uses SHA-256 and its output is the key in the session dictionary. [Token generation and storage][tokens] | An ordinary sign-in returned a 64-character hexadecimal identifier. Source establishes the random generator and hashed lookup; a single observed token does not measure entropy. | Partial runtime |
| SR3 | Invalidate the prior identifier presented by the same browser before issuing a replacement. | `create_session()` hashes and removes the incoming `session_id`, if present, before it generates the new identifier. This requirement concerns the cookie presented by the client. [Session creation][tokens] | Source only for prior-session replacement. The smoke run did not verify rejection of a replaced identifier or claim that signing in revokes all other sessions for the account. | Source only |
| SR4 | Serve the app over HTTPS with a `Secure`, `HttpOnly`, `SameSite=Strict` session cookie. | The login response sets those flags and the documented startup path binds to HTTPS using Flask's ad hoc SSL context. [Cookie settings][cookie] · [HTTPS startup][startup] | Confirmed HTTPS on `127.0.0.1:8000` and all three attributes in the login response. The local self-signed certificate does not establish certificate trust for deployment. | Pass in local scope |
| SR5 | Redirect requests with no valid session to login, including sessions idle for at least 15 minutes. | The session lookup rejects missing and unknown identifiers, removes sessions once idle time reaches 900 seconds, and updates activity on accepted requests. Protected handlers redirect when the lookup returns no session. [Timeout][timeout] · [Lookup][lookup] · [Home][home] | A normal browser session with no cookie received a redirect to login. The unknown-session and idle expiration behaviors were inspected in source; no 15-minute boundary was measured. | Partial runtime |
| SR6 | Destroy the session record at logout and expire its browser cookie. | The logout handler validates the form token, removes the matching hashed dictionary key, and expires the browser cookie on the redirect response. [Logout][logout] | Ordinary logout returned a redirect and `Max-Age=0`; the browser's next home request redirected to login. Server-side deletion was inspected in source. | Partial runtime |

## Local runtime record

Start the pinned checkout with the commands in the [target setup](target.md).
Run `python audits/mp2/g48/smoke_https.py` from the ByteForce checkout in a separate terminal while the pinned server is running. Enter the local demo passwords from G48’s README when prompted. Use a fresh app process; the probe saves a temporary change to the
standard demo account’s in-memory note. The run used independent cookie jars for
standard-user and administrator sessions and did not save or publish any values
from session cookies or form tokens.

| Check | Observed result |
| --- | --- |
| Open the app in a fresh session. | HTTPS reached `GET /` (302), followed by `GET /login` (200). |
| Sign in as a standard user. | `POST /login` returned 302 and the authenticated home returned 200. The sign-in response included all three cookie attributes and the expected token length. |
| Open and edit that account's own note. | Note and edit form returned 200. Saving returned 302 and the note then displayed the updated text with 200. |
| Sign out using the home form. | `POST /logout` returned 302 and expired the cookie with `Max-Age=0`. The login page returned 200. A subsequent home request redirected to login. |
| Sign in as an administrator and open the dashboard. | `POST /login` returned 302; the dashboard returned 200 and listed the seeded accounts. |

The final responses inspected in these workflows also included
`Cache-Control: no-store`. The run confirms the workflows and response attributes
above; it does not independently demonstrate that all of the requirements hold
under every condition.

[revision]: https://github.com/CS-456-Project-Team/MP2.1/tree/5b9c909062e971a56ef2a7a1ebd961705d18ec1b
[spec]: https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/CS456%20MP2.1_ans.pdf
[login]: https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L175-L202
[tokens]: https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L36-L58
[cookie]: https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L189-L199
[startup]: https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L368-L370
[timeout]: https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L33-L34
[lookup]: https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L61-L86
[home]: https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L125-L131
[logout]: https://github.com/CS-456-Project-Team/MP2.1/blob/5b9c909062e971a56ef2a7a1ebd961705d18ec1b/app.py#L222-L249
