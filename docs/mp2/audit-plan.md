# Mini Project 2 Audit Plan

## Status

The instructor-assigned target, test execution, evidence, and verdicts are pending. This document is a plan and template, not a completed assessment or a list of observed vulnerabilities.

## Target Record

Complete this record after the instructor assigns the defending team.

| Field | Value |
|---|---|
| Auditing team | ByteForce |
| Auditors | Youssef Benchouaf, Mark Robinson, Jane Rassadina, Nadya Radaeva |
| Defending team | Pending instructor assignment |
| Target repository | Pending assignment |
| Exact tested commit | Pending checkout; record the full SHA |
| Specifications document/version | Pending target review |
| Operating system and runtime | Pending execution |
| Setup commands, prerequisites, local URL/port | Pending target review |
| Test accounts and assessment dates | Pending execution |
| Public reproduction repository | https://github.com/ybenchouaf/cs456gp1 |

If the target changes during assessment, identify the revision used by each test.

## Environment and Evidence

1. Run the assigned application locally from its README in a fresh environment.
2. Record commands, prerequisites, runtime versions, and setup blockers.
3. Inventory the target's stated requirements and relevant implementation paths.
4. Put reusable scripts and payload templates under **audits/mp2/**.
5. Put sanitized requests, responses, screenshots, and results under **audits/mp2/evidence/**.
6. Identify the exact target commit, case ID, expected result, and observed result in each evidence record.

A setup blocker does not establish that an unrelated security requirement fails. Use only the assigned local application and its test accounts. Keep generated databases, private data, passwords, and live session tokens out of committed evidence; show where freshly created test credentials or tokens belong in reproduction templates.

## Requirements Compliance Matrix

Test at least four requirements stated by the defending team. Preserve their identifiers and wording rather than substituting our own requirements.

After executing a test, use **Pass**, **Partial**, or **Fail** and explain the scope of the verdict. Unexecuted or blocked cases stay pending and do not count toward the four completed verifications.

| Target requirement ID and wording | Methodology and prerequisites | Expected behavior | Observed result | Verdict | Evidence and code references |
|---|---|---|---|---|---|
| Pending selection 1 | Not executed | Pending specification | Pending | Pending | Pending |
| Pending selection 2 | Not executed | Pending specification | Pending | Pending | Pending |
| Pending selection 3 | Not executed | Pending specification | Pending | Pending | Pending |
| Pending selection 4 | Not executed | Pending specification | Pending | Pending | Pending |

A Pass supports only the tested scope; it is not proof that the entire application is secure.

## Architecture Breaker Tests

Execute at least three detailed cases selected after reviewing the target. These are candidate tests, not findings:

| Candidate | Probe | Required evidence |
|---|---|---|
| Session fixation | Obtain or supply a pre-login identifier, authenticate, compare identifiers, and replay the old identifier. | Before/after requests, redacted identifier comparison, replay result, session-creation code. |
| Stale session replay | Copy a valid token, log out or reach timeout, then replay the token. | Lifecycle sequence, timing/control method, replay response, revocation or expiration code. |
| Ownership or role bypass | Use user A's session against user B's resource and attempt an administrator-only action. | Account/resource ownership, modified requests, responses, authorization code. |
| Cookie exposure | Inspect cookie flags and session identifiers in URLs. | Set-Cookie headers, deployment scheme, URL evidence, cookie configuration. Interpret Secure behavior in its documented HTTP/HTTPS context. |
| CSRF | Send a state-changing authenticated request without, or with an invalid, required CSRF token. | Request origin/content type, payload, response, resulting state, enforcement code. |
| Other target-specific weakness | Probe relevant login controls or injection paths identified in the implementation. | Exact request/payload, response, resulting state, affected code. |

Use this format for each executed case:

### AB-XX: Test Title

- **Target revision:** full commit SHA.
- **Claim or omitted threat:** requirement ID, or explain the missing specification.
- **Architecture assumption:** the assumption challenged by this test.
- **Prerequisites:** accounts, roles, resource IDs, setup, and starting state.
- **Reproduction steps:** numbered commands, HTTP requests, payloads, scripts, or browser steps.
- **Expected secure behavior:** observable result.
- **Observed behavior:** actual response and resulting state.
- **Evidence:** public request/response/script/screenshot links.
- **Outcome:** reproduced vulnerability, defense held, or inconclusive; explain why.
- **Root cause or defense:** specific code/configuration and how it caused the result.
- **Remediation:** concrete change where warranted, plus a verification check.

Successful exploitation is not required. For blocked attacks, provide rigorous evidence explaining why the defense held. Resolve or replace inconclusive cases before counting three complete cases.

## Omission and Design Gap Analysis

Distinguish an **implementation flaw** (a stated requirement is not enforced), a **specification gap** (a relevant threat was omitted), and a **defense that held**.

Provide at least two recommendations even if all attacks were blocked.

| Recommendation | Supporting observation or limitation | Specific code/configuration change | Verification |
|---|---|---|---|
| Pending recommendation 1 | Pending assessment | Pending review | Pending check |
| Pending recommendation 2 | Pending assessment | Pending review | Pending check |

Ground recommendations in the target's actual implementation and observed results. Do not invent vulnerabilities.

## Report and Submission

The final PDF identifies both teams and all ByteForce members; includes the four-or-more-requirement compliance matrix, at least three detailed attack cases, the public evidence link, and omission/design gap analysis with at least two recommendations.

The discussion title is **<target team name>, audited by ByteForce**. Its contents provide the audit PDF or an accessible link. The report submitter must also make the corresponding discussion post.

See the [submission checklist](submission-checklist.md) for deadlines and the unresolved video requirement.

