# Independent Security Requirements Verification

## Audit Information

- Auditing team: ByteForce
- Defending team: teamdev
- Application: Datebook
- Auditor: Nadya Radaeva
- Issue: #44
- Target commit: `4ba40958dc5db9776700234f611ba0e73f3db9dc`
- Environment: macOS
- Test framework: Python unittest

## R1 — Password Storage

### Original Requirement

The system shall store user passwords only as salted scrypt
hashes, never as plaintext or reversible encryption.

### Methodology

Independent automated tests were executed using isolated
SQLite databases initialized by the target application.

The verification included inspection of stored password hashes,
salt uniqueness, password verification, and database schema.

### Reproduction

Configure the three seeded demonstration account passwords
using the following environment variables:

- DATEBOOK_USER1_PASSWORD
- DATEBOOK_USER2_PASSWORD
- DATEBOOK_ADMIN_PASSWORD

From the ByteForce repository root, execute:

    ../cs456-calendar-webapp/.venv/bin/python audits/mp2/tests/verify_requirements.py R1PasswordStorage

### Expected and Observed Results

| Test ID | Expected Result | Observed Result | Verdict |
|---|---|---|---|
| R1-T01 | Stored hashes have a valid scrypt structure | All inspected hashes had the expected structure | Pass |
| R1-T02 | Password salts are nonempty and unique | All inspected salts were nonempty and unique | Pass |
| R1-T03 | Correct passwords match and incorrect passwords are rejected | Verified successfully for all three seeded accounts | Pass |
| R1-T04 | Users table contains a password_hash column and no plaintext password columns | Expected schema checks passed | Pass |

### Execution Results

    Ran 4 tests in 0.745s

    OK

### Implementation References

- `datebook/db.py` — database schema and password hash generation.
- `datebook/auth.py` — password verification.

### Execution Notes

Initial test executions encountered incorrect or missing local
test credentials and a database connection cleanup warning
in the independent audit script.

These test infrastructure issues were corrected before the
final successful execution. They do not represent defects
in the target application.

### Overall Verdict: PASS

All four independent tests passed. The observed results
support compliance with R1 within the tested scope.

### Limitations

Verification covers the seeded accounts, stored password hash
structure, password verification, and inspected database schema.
It does not establish the absence of plaintext passwords
across every possible application storage location.

### Evidence

- [Independent test script](../tests/verify_requirements.py)
- [Defender test baseline](defender-test-results.md)
- [Target record](../target.md)

---

## R2 — Login Throttling

### Original Requirement

The system shall lock a username for 15 minutes after
5 failed sign-in attempts within 15 minutes, and shall
apply the same lockout and the same error message whether
or not the username exists.

### Methodology

Independent automated tests were executed using Flask
test clients and isolated SQLite databases.

The verification included HTTP response status codes,
database failure counters, lockout timestamps, simulated
lockout expiration, and error message consistency for
existing and nonexistent usernames.

### Reproduction

From the ByteForce repository root, execute:

    ../cs456-calendar-webapp/.venv/bin/python audits/mp2/tests/verify_requirements.py R2LoginThrottling

### Expected and Observed Results

| Test ID | Expected Result | Observed Result | Verdict |
|---|---|---|---|
| R2-T01 | Five failed attempts trigger a lockout | Failure counter reached five and subsequent authentication returned HTTP 429 | Pass |
| R2-T02 | Lockout duration is approximately 900 seconds | Remaining duration was within the expected 895–900 second tolerance | Pass |
| R2-T03 | Authentication succeeds after lockout expiration | Authentication returned HTTP 302 and the failure record was removed | Pass |
| R2-T04 | Nonexistent usernames receive equivalent lockout enforcement | Five failures triggered a lockout and the subsequent attempt returned HTTP 429 | Pass |
| R2-T05 | Existing and nonexistent usernames receive the same generic authentication error | Both returned HTTP 401 and contained the expected generic error message | Pass |
| R2-T06 | Failure counter resets after the original 900-second counting window expires | Counter reset to one after 901 simulated seconds, a new counting window was established, and no lockout was applied | Pass |

### Execution Results

    Ran 6 tests in 1.755s

    OK

### Implementation References

- `datebook/auth.py` — failure tracking, lockout enforcement,
  credential verification, and failure record cleanup.
- `datebook/config.py` — maximum login failures and lockout duration.
- `datebook/__init__.py` — login request handling.
- `datebook/db.py` — login_attempts database schema.

### Overall Verdict: PASS

All six independent tests passed. The observed results
support compliance with R2 within the tested scope,
under a fixed-window interpretation of the requirement.

### Additional Design Observation

The application implements a fixed counting window based
on the timestamp of the first failed authentication attempt.

R2-T06 independently confirmed that the failure counter
resets when the original counting window expires.

The specification does not explicitly distinguish between
fixed-window and rolling-window failure counting.

### Recommendation

Clarify whether the 15-minute counting interval should
be fixed or rolling. Consider rolling-window enforcement
if the intended security policy requires counting all
failed authentication attempts within any consecutive
15-minute period.

### Limitations

- Lockout expiration was simulated using an isolated database.
- Counting-window expiration was verified using a simulated clock.
- Error message verification did not compare response timing.
- Rolling-window enforcement was not independently verified.

The fixed-window behavior is a documented design observation,
not a confirmed implementation vulnerability.

### Limitations

Lockout expiration was simulated by modifying the isolated
database rather than waiting 15 minutes.

Error message verification checked the expected generic
message and HTTP status, not complete response equivalence
or response timing.

Failure counting across overlapping 15-minute windows
has not yet been independently verified.

### Evidence

- [Independent test script](../tests/verify_requirements.py)
- [Defender test baseline](defender-test-results.md)
- [Target record](../target.md)

---

## R3 — Session Token Security

### Original Requirement

The system shall generate each session ID with a
cryptographically secure random generator providing at
least 256 bits of entropy, send it only in a cookie flagged
HttpOnly and SameSite=Strict, and store only its SHA-256
hash on the server.

### Methodology

Independent automated tests were executed using Flask
test clients and isolated SQLite databases.

The verification included session token decoding,
token uniqueness, HTTP cookie attribute inspection,
independent SHA-256 hash calculation, database inspection,
and examination of HTTP response bodies and redirect URLs.

### Reproduction

From the ByteForce repository root, execute:

    ../cs456-calendar-webapp/.venv/bin/python audits/mp2/tests/verify_requirements.py R3SessionTokenSecurity

### Expected and Observed Results

| Test ID | Expected Result | Observed Result | Verdict |
|---|---|---|---|
| R3-T01 | Session token decodes to 32 bytes | Decoded token contained exactly 32 bytes | Pass |
| R3-T02 | Independently generated session tokens are unique | All 20 generated session tokens were distinct | Pass |
| R3-T03 | Session cookie includes HttpOnly and SameSite=Strict | Both required cookie attributes were present | Pass |
| R3-T04 | Server stores the SHA-256 hash rather than the raw session identifier | Independently calculated hash matched the stored identifier; raw token was absent from the identifier column | Pass |
| R3-T05 | Raw session token is absent from inspected response bodies and redirect URLs | No raw token exposure was detected in the inspected responses | Pass |

### Execution Results

    Ran 5 tests in 0.714s

    OK

### Implementation References

- `datebook/sessions.py` — session token generation,
  SHA-256 hashing, and server-side session storage.
- `datebook/__init__.py` — session cookie issuance
  and HTTP cookie security attributes.
- `datebook/config.py` — cookie configuration.
- `datebook/db.py` — sessions database schema.

### Source Code Verification

The session implementation uses secrets.token_urlsafe(32)
to generate session identifiers from 32 cryptographically
secure random bytes.

The token_hash() function calculates the SHA-256 hash
of the session identifier before server-side storage.

These implementation observations complement the
independent runtime test results.

### Overall Verdict: PASS

All five independent tests passed. Runtime verification
and source code inspection support compliance with R3
within the tested scope.

### Limitations

- Token size and uniqueness testing alone do not prove
  cryptographic randomness or entropy.
- Database verification covers the session identifier column,
  not every possible server-side storage location.
- Token exposure verification covers selected HTTP responses
  and redirect URLs.
- Cookie attributes were verified in the local test environment.
- The Secure cookie attribute was not evaluated as an R3
  compliance criterion because it is not explicitly required
  by R3.

No raw session identifiers or cookie values are included
in the published test evidence.

### Evidence

- [Independent test script](../tests/verify_requirements.py)
- [Defender test baseline](defender-test-results.md)
- [Target record](../target.md)

---

## R4 — Session Termination

### Original Requirement

The system shall invalidate a session on the server when
the user signs out, after 15 minutes without activity,
and 8 hours after it was created, whichever comes first.

### Methodology

Independent automated tests were executed using Flask
test clients and isolated SQLite databases.

The verification included logout behavior, server-side
session record removal, simulated inactivity expiration,
activity timestamp refresh, absolute session expiration,
and timeout configuration inspection.

### Reproduction

From the ByteForce repository root, execute:

    ../cs456-calendar-webapp/.venv/bin/python audits/mp2/tests/verify_requirements.py R4SessionTermination

### Expected and Observed Results

| Test ID | Expected Result | Observed Result | Verdict |
|---|---|---|---|
| R4-T01 | Logout removes the server-side session record and prevents authenticated access | Session record was removed and subsequent protected-page access redirected to login | Pass |
| R4-T02 | Session expires after 901 seconds of inactivity | Protected-page access redirected to login and the expired session record was removed | Pass |
| R4-T03 | Session remains valid after 899 seconds of inactivity and refreshes its activity timestamp | HTTP 200 was returned and last_seen was updated | Pass |
| R4-T04 | Session expires after 28801 seconds regardless of recent activity | Protected-page access redirected to login and the expired session record was removed | Pass |
| R4-T05 | Timeout configuration matches the stated requirement | Inactivity timeout was 900 seconds and absolute timeout was 28800 seconds | Pass |

### Execution Results

Total tests: 5
Passed: 5
Failed: 0

### Implementation References

- `datebook/sessions.py` — session loading, expiration,
  activity timestamp updates, and session destruction.
- `datebook/__init__.py` — logout handling and
  protected-route authentication.
- `datebook/config.py` — inactivity and absolute
  timeout configuration.
- `datebook/db.py` — sessions database schema.

### Overall Verdict: PASS

All five independent tests passed. The observed results
support compliance with R4 within the tested scope.

The application successfully invalidated sessions
following logout, inactivity expiration, and absolute
expiration, including removal of the corresponding
server-side session records.

### Limitations

- Elapsed time was simulated by modifying timestamps
  in isolated test databases.
- Expiration was verified upon subsequent HTTP requests,
  rather than through background session cleanup.
- Exact expiration boundaries of 900 and 28800 seconds
  were not independently tested.
- Logout verification confirmed server-side record removal
  and subsequent access denial, but did not explicitly
  replay the previous session token.

### Evidence

- [Independent test script](../tests/verify_requirements.py)
- [Defender test baseline](defender-test-results.md)
- [Target record](../target.md)

---

## R5 — Session Rotation

### Original Requirement

The system shall issue a new session ID on successful
sign-in and invalidate the session ID used before sign-in.

### Methodology

Independent automated tests were executed using Flask
test clients and isolated SQLite databases.

Verification included comparison of pre-login and
post-login session identifiers, server-side session
record removal, authenticated session ownership,
and unsuccessful authentication handling.

### Reproduction

From the ByteForce repository root, execute:

    ../cs456-calendar-webapp/.venv/bin/python audits/mp2/tests/verify_requirements.py R5SessionRotation

### Expected and Observed Results

| Test ID | Expected Result | Observed Result | Verdict |
|---|---|---|---|
| R5-T01 | Successful authentication generates a new session identifier | Pre-login and post-login session identifiers were different | Pass |
| R5-T02 | Original session record is removed after authentication | Pre-login session record was absent from the database | Pass |
| R5-T03 | New session is associated with the authenticated user | Correct user ID was stored and protected-page access returned HTTP 200 | Pass |
| R5-T04 | Failed authentication does not establish an authenticated session | Login returned HTTP 401, session remained anonymous, and protected-page access redirected to login | Pass |

### Execution Results

    Ran 4 tests in 0.704s

    OK

### Implementation References

- `datebook/__init__.py` — authentication and session rotation.
- `datebook/sessions.py` — session creation and destruction.
- `datebook/db.py` — sessions database schema.

### Overall Verdict: PASS

All four independent tests passed. The observed results
support compliance with R5 within the tested scope.

Successful authentication generated a new session
identifier, removed the original server-side session
record, and established the correct authenticated
user association.

### Limitations

The original session identifier was not explicitly
replayed following successful authentication.

Server-side invalidation was verified through direct
database inspection.

No raw session identifiers are included in the
published evidence.

### Evidence

- [Independent test script](../tests/verify_requirements.py)
- [Defender test baseline](defender-test-results.md)
- [Target record](../target.md)