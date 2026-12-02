# Mini Project 2 Work Plan

## Status

Issues are created in the existing repository. Only #35 is assigned to Youssef;
other owners and reviewers will be agreed asynchronously in Teams. The app and
stack are the architecture baseline for review, not a decision recorded in the
meeting transcript.

Issue bodies retain the previous `Description`, `Tasks`, and `Acceptance Criteria`
structure. Priorities use `priority:P0` and `priority:P1` labels. New project labels
are `mp2-part1` and `mp2-part2`; old `part1`/`part2` labels remain Mini Project 1.

## Issue Map

| Issue | Work | Priority | Owner |
|---|---|---|---|
| [#35](https://github.com/ybenchouaf/cs456gp1/issues/35) | Repo, scaffold, README and architecture | P0 | Youssef |
| [#36](https://github.com/ybenchouaf/cs456gp1/issues/36) | Review security scenarios and requirements baseline | P0 | Open |
| [#37](https://github.com/ybenchouaf/cs456gp1/issues/37) | SQLite storage and seeded accounts | P0 | Open |
| [#38](https://github.com/ybenchouaf/cs456gp1/issues/38) | Authentication and session lifecycle | P0 | Open |
| [#39](https://github.com/ybenchouaf/cs456gp1/issues/39) | Private notes and administrator authorization | P0 | Open |
| [#40](https://github.com/ybenchouaf/cs456gp1/issues/40) | Browser interface | P1 | Open |
| [#41](https://github.com/ybenchouaf/cs456gp1/issues/41) | Portable setup and security verification | P0 | Open |
| [#42](https://github.com/ybenchouaf/cs456gp1/issues/42) | Specifications PDF and Part 1 submission | P1 | Open |
| [#43](https://github.com/ybenchouaf/cs456gp1/issues/43) | Assigned audit target and environment | P0 | Open |
| [#44](https://github.com/ybenchouaf/cs456gp1/issues/44) | Verify at least four target requirements | P0 | Open |
| [#45](https://github.com/ybenchouaf/cs456gp1/issues/45) | At least three adversarial test cases | P0 | Open |
| [#46](https://github.com/ybenchouaf/cs456gp1/issues/46) | Audit PDF, two recommendations and Part 2 submission | P1 | Open |

## Branch and PR Workflow

Continue `feature/<issue-number>-<short-slug>`, for example
`feature/38-session-lifecycle`. Branch from current `main`; use imperative commit
and PR titles, reviewable changes, relevant tests, and `Closes #N` in PR bodies.
Agree reviewers in Teams. Do not include other people's incomplete work or merge
unrelated old PRs as part of setup.

## Native Relationships and Board

The following plan is recorded for GitHub's native blocked-by relationships:

| Issue | Blocked by |
|---|---|
| #35 | None |
| #36 | #35 |
| #37, #38, #39, #40 | #36 |
| #41 | #37, #38, #39, #40 |
| #42 | #36, #41 |
| #43 | #35, plus the external instructor assignment |
| #44, #45 | #43 |
| #46 | #44, #45 |

Storage, sessions, protected operations and UI may be developed in parallel
after baseline review; integration awaits all four. Audit work also needs the
assigned target, which cannot be inferred or supplied in advance.

**Native metadata is pending application.** The available GitHub connection can
write issues and repository contents but does not expose Projects/dependency
writes. The browser session was signed out. From an already authenticated GitHub
CLI workstation, run the recorded, repeatable operation:

```powershell
python tools/configure_mp2_project.py
```

This adds the blockers and issues to the existing user project #1 without
changing old issue labels, assignees or existing unrelated relationships. It then
reads back and verifies the changes. Use `--check` for read-only verification,
`--dependencies-only` if Projects access is unavailable, or `--project-number N`
if the team chooses a different board. GitHub CLI may require the `project` scope
for Projects operations. Issue identities are checked before mutations.

The manifest is `tools/mp2_project.json`. Update it if the team changes the graph.
Replace this pending status with the actual result after the command succeeds.

## Next Team Decisions

- Review the working app/stack, QAS, requirements, and interfaces.
- Claim remaining issues and agree reviewers and internal integration dates.
- Confirm exact Canvas deadlines; the meeting discussed December 4 and 11.
- Clarify whether any video is required, for which part, with what content/length.
- Choose each part's report uploader and corresponding discussion poster.
