# Mini Project 2 Submission Checklist

## Status and Ownership

Unchecked items are pending, not claims of completion.

- **Team:** ByteForce, as shown in the team's Canvas discussion pages.
- **Members:** Youssef Benchouaf, Mark Robinson, Jane Rassadina, Nadya Radaeva.
- Youssef owns the repository and architecture foundation.
- Remaining implementation, testing, report, and submission ownership is agreed asynchronously in Teams.
- The meeting discussed **December 4, 2026** for Part 1 and **December 11, 2026** for Part 2. Confirm exact due times and timezone in Canvas.

## Team and Timing

- [ ] Team spreadsheet and Canvas membership identify the final team name and all four members.
- [ ] Exact Canvas deadlines and timezone are verified.
- [ ] Owners, reviewers, dependencies, and internal integration dates are agreed.
- [ ] One person is identified for each part's document submission and related discussion post.

## Part 1: Blue Team

### Specifications PDF

- [ ] Team name and every teammate's first and last name are present.
- [ ] At least two QAS tables contain Source, Stimulus, Environment, Artifact, Response, and Response Measure.
- [ ] There are 4–8 numbered, atomic, testable, measurable, and unambiguous security requirements.
- [ ] Requirements cover authentication, session lifecycle, and access control.
- [ ] Each requirement states where and how it is enforced.
- [ ] The public GitHub repository link appears in the PDF.
- [ ] Final specifications match implemented behavior and the tested revision.
- [ ] The final PDF is in the public repository and linked from the Mini Project 2 README.

### Runnable Application and README

- [ ] Public source includes one-command or clearly scripted setup.
- [ ] Fresh-checkout setup has been verified.
- [ ] Prerequisites, installation, exact local URL/port, and startup/test commands are explicit.
- [ ] Setup avoids OS-specific paths, platform-locked binaries, and undocumented local database services.
- [ ] Windows, macOS including Apple Silicon, and Linux portability is addressed.
- [ ] Pre-seeded user1, user2, and admin credentials are documented and work.
- [ ] Anonymous visitors, standard users, and administrators have the required distinct behavior.
- [ ] High-entropy identifiers, server-side session state, and request-time session validation are implemented.
- [ ] Standard users can access or modify only their own resources.
- [ ] Administrator operations are protected server-side.
- [ ] At least two protected operations are implemented.
- [ ] Every numbered requirement is implemented and has recorded verification.
- [ ] README status and deployment limitations accurately distinguish completed work from plans.

### Submission and Discussion

- [ ] Submit one specifications PDF through the Part 1 Canvas assignment.
- [ ] The same submitter makes the corresponding discussion post.
- [ ] Thread title is **ByteForce**; contents include the public repository link.
- [ ] The linked repository contains runnable source, README setup instructions, seeded accounts, and the specifications PDF.
- [ ] Public accessibility is independently checked.
- [ ] There is only one submission per group.

## Part 2: Red Team

Use the [audit plan](audit-plan.md) for target records, the compliance matrix, and test-case templates.

### Target and Public Evidence

- [ ] Record the instructor-assigned target team and repository.
- [ ] Record the exact tested commit, specifications, runtime, setup, and local URL.
- [ ] Run the assigned application locally.
- [ ] Commit reproducible scripts, payload templates, and sanitized evidence to a public GitHub repository.
- [ ] Evidence identifies the tested revision and actual observed results.
- [ ] Private data, generated databases, and live credentials/tokens are excluded from public evidence.

### Security Assessment and Audit PDF

- [ ] Auditing team name, all auditing teammates' full names, and defending team name are present.
- [ ] At least four defending-team requirements have been tested.
- [ ] Compliance matrix gives each requirement, methodology, Pass/Partial/Fail verdict, and evidence.
- [ ] At least three detailed attack/architecture-breaker cases have been executed and documented.
- [ ] Cases include reproducible steps and payloads, requests, scripts, or screenshots.
- [ ] Blocked attacks include rigorous evidence explaining why the defense held.
- [ ] Implementation flaws and specification gaps are distinguished.
- [ ] Omission and design gap analysis is included.
- [ ] At least two concrete recommendations are included even if no attack succeeded.
- [ ] Recommendations reference specific code/configuration fixes where applicable.
- [ ] The public reproduction/evidence repository link appears in the report.
- [ ] Unexecuted or inconclusive tests are not presented as completed findings.

### Submission and Discussion

- [ ] Submit one final Security Assessment & Audit Report PDF through Part 2 Canvas.
- [ ] The same submitter makes the corresponding discussion post.
- [ ] Thread title is **<target team name>, audited by ByteForce**.
- [ ] Discussion contains the PDF or a link accessible to the target team, TAs, and classmates.
- [ ] Public report/evidence links are independently checked.
- [ ] There is only one submission per group.
- [ ] The team reviews feedback posted about our own application.

## Video Requirement: Pending Clarification

The November 24 announcement says to upload videos as **unlisted YouTube videos** and submit links instead of downloadable files. Neither supplied assignment brief lists a video deliverable, and the supplied November 30 lecture does not resolve the discrepancy.

- [ ] Ask Viktoria/TAs whether a video is required.
- [ ] If required, confirm which part(s), content, length, and submission location.
- [ ] Record the clarification and agree on recording/upload ownership.
- [ ] If required, upload unlisted YouTube video(s) and verify the submitted links.

Do not infer a presentation requirement or duration from the upload-format announcement alone.

## Individual Reflection

Neither supplied Mini Project 2 brief requires an individual reflection.

