# Defender Security Test Baseline

## Audit Information

| Field | Value |
|---|---|
| Auditing team | ByteForce |
| Defending team | teamdev |
| Application | Datebook |
| Auditor | Nadya Radaeva |
| Audit issue | #44 |
| Execution date | December 8, 2026 |
| Operating system | macOS |
| Target commit | `4ba40958dc5db9776700234f611ba0e73f3db9dc` |
| Test framework | Python unittest |
| Test source | `tests/test_security.py` |

## Objective

Execute the defending team's existing automated security tests
to establish a baseline before conducting independent
requirements verification.

## Prerequisites

- Datebook repository cloned locally.
- Target repository checked out at the pinned commit.
- Application dependencies installed in the virtual environment.
- Target working tree clean.

See [target setup documentation](../target.md).

## Reproduction Command

From the Datebook repository root:

    .venv/bin/python -m unittest -v

## Expected Result

All existing security tests execute successfully.

## Observed Result

All 23 existing tests passed.

    ----------------------------------------------------------------------
    Ran 23 tests in 4.793s

    OK

## Execution Summary

| Metric | Result |
|---|---:|
| Total tests | 23 |
| Passed | 23 |
| Failed | 0 |
| Errors | 0 |
| Pass rate | 100% |
| Execution time | 4.793 seconds |

## Requirement Coverage

| Requirement | Security area | Executed | Passed |
|---|---|---:|---:|
| R1 | Password storage | 1 | 1 |
| R2 | Login throttling | 3 | 3 |
| R3 | Session token security | 3 | 3 |
| R4 | Session termination | 3 | 3 |
| R5 | Session rotation | 2 | 2 |
| R6 | Event ownership | 5 | 5 |
| R7 | Administrator authorization | 3 | 3 |
| R8 | CSRF protection | 2 | 2 |
| Additional | Input validation | 1 | 1 |
| Total | | 23 | 23 |

## Test Isolation

The defending team's tests use Flask test clients and temporary
SQLite databases. Each test creates an isolated database,
which is removed during test cleanup.

## Assessment

The defending team's existing automated security test suite
executed successfully on macOS.

These results establish a baseline but do not independently
demonstrate complete compliance with R1-R8.

Review of the existing test implementation identified additional
verification opportunities, including:

- Exact login lockout duration and failure-counting boundaries.
- SHA-256 correspondence between issued and stored session identifiers.
- Session expiration boundaries and server-side record removal.
- Removal of the pre-login session after authentication.
- Administrator access to other users' private events.
- Administrator role revalidation during an active session.
- CSRF enforcement across all state-changing routes.
- Handling of malformed CSRF tokens.

These observations represent test coverage opportunities,
not confirmed application vulnerabilities.

Final requirement compliance verdicts will be determined
through independent verification.

## Related Evidence

- [Target record](../target.md)
- [Independent test implementation](../tests/verify_requirements.py)
- [Independent test results](independent-test-results.txt)
- [Requirement verification](requirement-verification.md)
- [Compliance matrix](../compliance-matrix.md)