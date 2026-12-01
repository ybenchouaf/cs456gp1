# Mini Project 2 Security Requirements and Quality Attribute Scenarios

## Status

This is the initial security specification for the Private Notes application. It defines proposed implementation and review contracts for Mini Project 2, Part 1. The team must review the requirements before implementing the security components.

[Issue #36](https://github.com/ybenchouaf/cs456gp1/issues/36) tracks review of this security baseline. [Issue #35](https://github.com/ybenchouaf/cs456gp1/issues/35) supplies the repository and architecture foundation; its landing page and health endpoint do not implement this specification.

All authentication, session, authorization, CSRF, database, and seeded-account behavior described here is **planned pending implementation and verification**. A running foundation or health endpoint does not demonstrate compliance with these requirements. Verification IDs below describe acceptance tests to be added; they are not test results.

See the [architecture and shared interfaces](design.md) and [setup and project status](README.md). The final specifications PDF must reflect the implemented behavior and its actual verification evidence.

## Application and Environment

The proposed application stores private notes. A standard user may create, view, update, and delete only their own notes. An administrator may access a separate protected user-list operation; administrator status does not grant access to other users' private notes through the standard note endpoints.

The local demonstration runs at `http://127.0.0.1:8000` using Flask and SQLite. Seeded `user1`, `user2`, and `admin` accounts and separate users' notes will be provided by the implementation. Account passwords and reset instructions must appear in the README when that flow is available.

Shared settings are:

| Setting | Value |
|---|---|
| Host | `HOST = "127.0.0.1"` |
| Port | `PORT = 8000` |
| Absolute authenticated-session lifetime | `SESSION_TTL_SECONDS = 600` |
| Session identifier randomness | `SESSION_TOKEN_BYTES = 32` |
| Session cookie name | `SESSION_COOKIE_NAME = "mp2_session"` |
| Secure-cookie flag in the local HTTP profile | `COOKIE_SECURE = False` |
| CSRF request header | `X-CSRF-Token` |

The browser receives an opaque session identifier. The server resolves the identifier against server-side session state and obtains identity and role from trusted server records. Flask's default signed client-side session is not the selected session store.

## Quality Attribute Scenarios

### QAS 1: Authentication and Session Fixation

| QAS Component | Description |
|---|---|
| Source | An anonymous legitimate user or an attacker who knows a browser's pre-login session identifier. |
| Stimulus | The browser submits valid or invalid login credentials while holding a pre-login session. |
| Environment | The local application is running with the seeded standard-user and administrator accounts. The request has valid JSON and the pre-login session's CSRF token. |
| Artifact | Authentication component, server-side session store, and response cookie. |
| Response | The server verifies the password against its stored salted adaptive hash. Successful authentication replaces the prior session with a new authenticated session and applies the session-cookie policy. Invalid credentials establish no authenticated identity. |
| Response Measure | Each seeded account can authenticate using its documented password; incorrect or unknown credentials receive HTTP 401. Successful login produces a different session identifier generated from 32 cryptographically random bytes, and the previous identifier cannot authorize a protected request. Every issued session cookie passes the R5 policy checks. |

This scenario derives R1, R2, and R5.

### QAS 2: Expired or Logged-Out Session Replay

| QAS Component | Description |
|---|---|
| Source | A user or attacker holding a copy of a formerly authenticated session cookie. |
| Stimulus | The holder requests a protected operation after logout or at or after the session's absolute expiration deadline. |
| Environment | The application previously issued the session. Logout has completed, or the test clock has reached the stored expiration deadline. The browser's cookie value is replayed independently of its normal cookie deletion behavior. |
| Artifact | Server-side session resolver and protected application endpoints. |
| Response | The server denies authenticated authority to revoked or expired sessions. Repeated requests do not postpone expiration. |
| Response Measure | Replayed logged-out cookies and sessions with `now >= expires_at` receive HTTP 401 on protected requests. No private note is returned or changed. The stored deadline remains the original creation time plus 600 seconds, including after intervening valid requests. |

This scenario derives R3 and R4.

### QAS 3: Unauthorized Access and Forged State Changes

| QAS Component | Description |
|---|---|
| Source | An anonymous visitor, a standard user, or an external website inducing requests from an authenticated browser. |
| Stimulus | The source requests another user's note, requests an administrator operation without administrator authority, or sends a state-changing request without the resolved session's valid CSRF token. |
| Environment | The application contains two standard users with distinct private notes and one administrator. Tests of one control satisfy the other controls' prerequisites. |
| Artifact | Session-linked authorization, note queries, administrator endpoint, and CSRF validation. |
| Response | The server requires authentication, enforces note ownership and administrator role, and rejects forged mutations. A client-supplied user ID, role, or owner ID cannot grant authority. |
| Response Measure | Anonymous protected access receives HTTP 401. With valid authentication and any required CSRF token, another user's note receives HTTP 404 and a standard user's administrator request receives HTTP 403. With a valid session and otherwise valid mutation request, an absent or mismatched CSRF token receives HTTP 403. These rejected requests disclose no protected data and produce no corresponding state changes. |

This scenario derives R6, R7, and R8.

## Numbered Security Requirements

### R1: Credential Verification

The server shall establish an authenticated identity only when the submitted password verifies against the stored salted adaptive password hash for the submitted username. Invalid or unknown credentials shall receive HTTP 401 without creating an authenticated session.

- **QAS:** QAS 1.
- **Planned enforcement:** `mp2/auth.py` verifies credentials through `werkzeug.security.check_password_hash`; the seeded user records in SQLite contain hashes generated through `generate_password_hash(..., method="scrypt")`, never plaintext passwords. User identity and role come from the matching server record.
- **Verification V1:** Authenticate each seeded account; reject incorrect passwords and unknown usernames with the same generic error shape; inspect stored credentials to verify salted hashes; confirm rejected credentials create no authenticated server record.

### R2: Session Identifier Rotation

On each successful login, the server shall atomically replace the current browser session with an authenticated session whose identifier is freshly generated from `SESSION_TOKEN_BYTES = 32` cryptographically random bytes, invalidating the previous server-side session record before returning success.

- **QAS:** QAS 1.
- **Planned enforcement:** `mp2/sessions.py` generates the identifier with `secrets.token_urlsafe(32)` and uses one SQLite transaction for retirement of the previous record and creation of the replacement. Store the identifier's SHA-256 digest for lookup. The raw identifier is delivered only in the session cookie. Rotate the session-bound CSRF token at the same authentication boundary.
- **Verification V2:** Obtain a pre-login cookie through `GET /api/session`, log in with its CSRF token, and compare the old and new cookies. Replay the previous cookie against a protected endpoint and receive HTTP 401. Inspect the random-generation call and transaction boundaries; observing distinct example values alone does not prove entropy.

### R3: Absolute Session Expiration

The server shall reject an authenticated session when `now >= created_at + SESSION_TTL_SECONDS`, where `SESSION_TTL_SECONDS = 600`; requests made during the session shall not extend that deadline.

- **QAS:** QAS 2.
- **Planned enforcement:** `mp2/sessions.py` stores an absolute `expires_at` timestamp at creation and checks it during every authenticated request. Browser cookie expiration is additional client behavior, not the enforcement mechanism.
- **Verification V3:** Verify access immediately before the stored deadline and HTTP 401 at the exact deadline and afterward. Make intervening requests and confirm `expires_at` is unchanged. Use a controlled clock or isolated test data rather than waiting ten minutes.

### R4: Server-Side Logout Revocation

After successful logout, the server shall no longer accept the logged-out session identifier as authorization for any protected operation.

- **QAS:** QAS 2.
- **Planned enforcement:** `mp2/auth.py` and `mp2/sessions.py` remove the active server-side session record before the logout success response and clear the browser cookie. Logout requires the session's CSRF token under R8.
- **Verification V4:** Copy a valid authenticated cookie, complete logout with valid CSRF, then replay the copied cookie against protected read and mutation endpoints. Both receive HTTP 401; no private note is returned or changed. Confirm a freshly authenticated session still works independently.

### R5: Session Cookie Policy

Every issued `mp2_session` cookie in the local demonstration shall be host-only, use `Path=/`, and carry `HttpOnly` and `SameSite=Lax`. The `Secure` flag shall be enabled whenever the application is served over HTTPS; it is disabled only for the documented loopback HTTP demonstration profile.

- **QAS:** QAS 1.
- **Planned enforcement:** `mp2/sessions.py` explicitly supplies cookie attributes through `response.set_cookie(...)`, omitting `Domain`. Configuration uses `COOKIE_SECURE = False` for `http://127.0.0.1:8000`. A future HTTPS deployment must use `COOKIE_SECURE = True` and actual TLS; toggling a cookie flag does not provide TLS.
- **Verification V5:** Inspect `Set-Cookie` for the anonymous and authenticated session flows: cookie name, `HttpOnly`, `SameSite=Lax`, `Path=/`, and absent `Domain`. Check that the configured HTTPS cookie policy adds `Secure`. Verify cookie clearing uses the same name and path. Do not treat a Secure-cookie flag check as proof of encrypted transport.

### R6: Private Note Ownership

The server shall permit note listing, reading, updating, and deletion only for records whose `owner_id` equals the authenticated user's server-resolved ID. A request for an inaccessible individual note shall receive HTTP 404.

- **QAS:** QAS 3.
- **Planned enforcement:** `mp2/notes.py` and `mp2/authorization.py` constrain note queries and mutations by both record ID, when applicable, and current user ID. New-note ownership is assigned from the resolved session. Changing an owner ID or identity in request data cannot transfer authority. This rule also applies to administrator sessions using the standard note endpoints.
- **Verification V6:** Seed distinct notes for `user1` and `user2`. Each user can access their own notes; lists exclude the other user's notes. Cross-user read, update, and delete requests with otherwise valid prerequisites receive HTTP 404 and leave the record unchanged. Attempts to supply another owner ID do not create a note owned by that user.

### R7: Administrator Authorization

The server shall permit `GET /api/admin/users` only when the request's valid server-side session resolves to a user whose stored role is `admin`. An authenticated standard user shall receive HTTP 403; an anonymous or invalid session shall receive HTTP 401.

- **QAS:** QAS 3.
- **Planned enforcement:** `mp2/authorization.py` and administrator routes in `mp2/admin.py` check the trusted user record. A hidden UI control or client-provided role value is not authorization. The administrator response contains only documented account metadata, excluding password hashes and session secrets.
- **Verification V7:** Exercise the route as anonymous, `user1`, `user2`, and `admin`. Verify the specified status codes and that changing client-supplied role or user values cannot turn a standard session into an administrator session.

### R8: CSRF Validation for State Changes

The server shall reject every state-changing application request whose `X-CSRF-Token` header is absent or does not match the resolved server-side session's CSRF token, returning HTTP 403 without performing the requested state change.

- **QAS:** QAS 3.
- **Planned enforcement:** `mp2/sessions.py` and request validation in `mp2/authorization.py` compare the supplied token against the session's token using a constant-time comparison. `GET /api/session` establishes an anonymous session and exposes its separate CSRF token to the same-origin client so login can also be protected. This requirement applies to login, logout, and note creation/update/deletion. State-changing operations are not exposed as GET routes.
- **Verification V8:** With otherwise valid session, credentials, JSON, resource ownership, and route prerequisites, omit the header, use an incorrect value, or use another session's CSRF token for each mutation type. Receive HTTP 403 and verify unchanged state. Then verify the matching token permits the intended operation. SameSite cookie behavior alone does not satisfy this test.

## Traceability and Verification Status

| Requirement | QAS | Planned Component | Planned Acceptance Test | Status |
|---|---|---|---|---|
| R1 | QAS 1 | Authentication and seeded credential storage | V1 | Pending implementation and verification |
| R2 | QAS 1 | Session creation and rotation transaction | V2 | Pending implementation and verification |
| R3 | QAS 2 | Session resolver and stored deadline | V3 | Pending implementation and verification |
| R4 | QAS 2 | Logout and session revocation | V4 | Pending implementation and verification |
| R5 | QAS 1 | Explicit response-cookie policy | V5 | Pending implementation and verification |
| R6 | QAS 3 | Notes queries and ownership authorization | V6 | Pending implementation and verification |
| R7 | QAS 3 | Administrator role authorization | V7 | Pending implementation and verification |
| R8 | QAS 3 | Anonymous/authenticated CSRF validation | V8 | Pending implementation and verification |

The verification work is tracked in [Issue #41](https://github.com/ybenchouaf/cs456gp1/issues/41), with `tests/mp2/test_security.py` as the acceptance-test location. Focused tests may be added alongside it. Preserve the requirement and verification IDs when splitting tests. Record actual commands, observed results, and evidence before marking a requirement verified or describing it as implemented in the final PDF.

Implementation is divided across [Issue #37](https://github.com/ybenchouaf/cs456gp1/issues/37) for storage and seed data, [Issue #38](https://github.com/ybenchouaf/cs456gp1/issues/38) for authentication and sessions, [Issue #39](https://github.com/ybenchouaf/cs456gp1/issues/39) for authorization and protected operations, and [Issue #40](https://github.com/ybenchouaf/cs456gp1/issues/40) for the browser interface. [Issue #42](https://github.com/ybenchouaf/cs456gp1/issues/42) prepares the final specifications PDF after verification.

## Supporting Design Rules and Limits

- Resolve all database paths from the repository location. Keep generated database files under the ignored runtime directory, not in source control.
- Use parameterized SQL and request-scoped SQLite connections. Apply foreign-key enforcement to each connection. Do not execute request values as SQL.
- Escape note content in templates or render it through DOM `textContent`; do not insert untrusted content through raw HTML.
- Do not log session identifiers, CSRF tokens, passwords, or private note contents. Keep session identifiers out of URLs and browser storage.
- Disable cross-origin access by default. Return `Cache-Control: no-store` for session, authentication, and private-resource responses.
- The public seed credentials are demonstration fixtures, not production secrets. Keep the demonstration bound to loopback.
- The local HTTP profile does not provide confidentiality in transit and is not a production deployment. Neither this draft nor its eight requirements establishes comprehensive security against every attack; additional findings from code review and adversarial testing must be documented rather than assumed absent.
- The assignment requires the team to implement each stated requirement. Review and amend this document, its interfaces, and its tests together if the team changes the design.

## References

- [Flask: Sessions](https://flask.palletsprojects.com/en/stable/quickstart/#sessions): Flask's default signed client-side cookie mechanism differs from the selected server-side session store.
- [Flask: Security Considerations](https://flask.palletsprojects.com/en/stable/web-security/): cookie flags, CSRF considerations, and output escaping. Flask does not automatically provide CSRF validation.
- [Python: secrets](https://docs.python.org/3/library/secrets.html): secure token generation with an explicit byte count and constant-time token comparison.
- [Werkzeug: Security Helpers](https://werkzeug.palletsprojects.com/en/stable/utils/#werkzeug.security.generate_password_hash): salted password-hash generation and verification.
