# Security Requirements Compliance Matrix

## Audit Information

- Auditing team: ByteForce
- Defending team: teamdev
- Application: Datebook
- Auditor: Nadya Radaeva
- Issue: #44
- Date: December 8, 2026
- Environment: macOS
- Target commit: `4ba40958dc5db9776700234f611ba0e73f3db9dc`

## Audit Scope

Five of eight stated security requirements were independently
verified using source code inspection, automated tests,
HTTP response inspection, and isolated SQLite databases.

Setup and prerequisites are documented in [target.md](target.md).

## Compliance Matrix

| ID | Stated Requirement | Methodology | Expected Result | Observed Result | Verdict | Evidence |
|---|---|---|---|---|---|---|
| R1 | The system shall store user passwords only as salted scrypt hashes, never as plaintext or reversible encryption. | Hash, salt, password verification, and database inspection. | Salted scrypt storage. | Valid scrypt hashes with distinct salts; password verification successful. | PASS | [R1](evidence/requirement-verification.md#r1--password-storage) |
| R2 | The system shall lock a username for 15 minutes after 5 failed sign-in attempts within 15 minutes, and shall apply the same lockout and the same error message whether or not the username exists. | Failed authentication, lockout, expiration, and counting-window tests. | Consistent 15-minute lockout after five failures. | Lockout, expiration, generic errors, and fixed-window behavior verified. | PASS (tested scope) | [R2](evidence/requirement-verification.md#r2--login-throttling) |
| R3 | The system shall generate each session ID with a cryptographically secure random generator providing at least 256 bits of entropy, send it only in a cookie flagged HttpOnly and SameSite=Strict, and store only its SHA-256 hash on the server. | Source, token, cookie, response, and database inspection. | Secure token generation, transmission, and storage. | Required cookie flags, 32-byte tokens, and SHA-256 storage verified. | PASS | [R3](evidence/requirement-verification.md#r3--session-token-security) |
| R4 | The system shall invalidate a session on the server when the user signs out, after 15 minutes without activity, and 8 hours after it was created, whichever comes first. | Logout, simulated expiration, and database inspection. | Session invalidation after logout or expiration. | Session records removed and authenticated access denied. | PASS | [R4](evidence/requirement-verification.md#r4--session-termination) |
| R5 | The system shall issue a new session ID on successful sign-in and invalidate the session ID used before sign-in. | Session identifier comparison and database inspection. | New session issued and original session invalidated. | Identifier rotated, original record removed, and correct user associated. | PASS | [R5](evidence/requirement-verification.md#r5--session-rotation) |

## Design Observation

R2 uses a fixed failure-counting window. The specification
does not explicitly distinguish fixed and rolling windows.

Recommendation: Clarify the intended counting-window
semantics.

Classification: Specification ambiguity, not a confirmed
implementation failure.

## Execution Summary

| Requirement | Passed | Failed |
|---|---:|---:|
| R1 | 4 | 0 |
| R2 | 6 | 0 |
| R3 | 5 | 0 |
| R4 | 5 | 0 |
| R5 | 4 | 0 |
| **Total** | **24** | **0** |

Execution time: 4.777 seconds.

All five requirements passed within the tested scope.
R6–R8 were not independently tested in this assessment.

## Supporting Evidence

- [Detailed verification and implementation references](evidence/requirement-verification.md)
- [Independent execution results](evidence/independent-test-results.txt)
- [Defender baseline results](evidence/defender-test-results.md)
- [Reproducible test script](tests/verify_requirements.py)