# Adversarial session and access-control cases

Target: teamdev Datebook, pinned commit `4ba40958dc5db9776700234f611ba0e73f3db9dc` (2026-12-09 run). These are independent Flask test-client requests against the unmodified target with a fresh, temporary SQLite database and seeded accounts. The script asserts each outcome and prints only sanitized observations in [attack-cases.json](evidence/attack-cases.json). No raw cookie, CSRF token, password, or private event title is published.

## Reproduction

Clone the [target](https://github.com/landonholl/cs456-calendar-webapp), check out the pinned SHA, and install `requirements.txt` into a Python 3.9+ environment. Set `DATEBOOK_TARGET` to that checkout and set `DATEBOOK_USER1_PASSWORD` and `DATEBOOK_USER2_PASSWORD` to the seeded demo values from the target README. From this audit repo, run `python audits/mp2/attack_cases.py`. The command exits nonzero if a defense result differs. It uses Flask's request stack and actual SQLite persistence, but does not open a listening port or test browser SameSite behavior.

All four cases challenge the [QAS 1, 2, and 4 / R4–R8 claims](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/SPECIFICATIONS.md). `Cookie: datebook_session=<...>` below is schematic: the script obtains actual opaque cookie values from its local clients. `csrf_token=<current>` means the actual hidden form value parsed from the indicated page. The cookie name comes from `datebook/config.py`; the script uses that constant rather than hard-coding it.

## AB-01: Pre-login session fixation

- **Assumption challenged:** A planted anonymous session identifier might become authenticated when its browser signs in (R5).
- **Prerequisites:** Fresh database, anonymous victim client, seeded `user1` credentials, separate attacker client.
- **Requests and steps:** (1) Victim `GET /login`; save anonymous cookie A and the form's CSRF token. (2) Victim `POST /login` with form `username=user1&password=<seeded demo password>&csrf_token=<anonymous form token>` and cookie A. Save resulting cookie B. (3) Attacker `GET /calendar` with `Cookie: <session-cookie>=A`. (4) Victim `GET /calendar` with B.
- **Expected:** A and B differ, A is rejected, B accesses the private calendar.
- **Observed:** Login 302; `id_rotated=true`; A received 302 to `/login`; B received 200. See `AB-01_fixation` in [sanitized results](evidence/attack-cases.json).
- **Outcome and defense:** Blocked. [`login()`](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/datebook/__init__.py) destroys the anonymous session row before [`sessions.create()`](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/datebook/sessions.py) issues B. The attacker receives no authenticated identity through A.

## AB-02: Replay after sign-out

- **Assumption challenged:** A copied authenticated cookie could remain useful after logout (R4).
- **Prerequisites:** Same isolated database; `user1` signed in as above; attacker can copy the current cookie value in this controlled test.
- **Requests and steps:** (1) Save `user1` cookie B. (2) Victim `GET /calendar` to read its current CSRF field, then `POST /logout` with B and form `csrf_token=<current>`. (3) Attacker `GET /calendar` with B. (4) Query `SELECT COUNT(*) FROM sessions WHERE user_id=(SELECT id FROM users WHERE username='user1')`.
- **Expected:** Old cookie redirected to login; no authenticated `user1` session row.
- **Observed:** Logout 302; replay 302 to `/login`; row count 0. See `AB-02_logout_replay` in [results](evidence/attack-cases.json).
- **Outcome and defense:** Blocked. [`logout()`](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/datebook/__init__.py) calls [`sessions.destroy()`](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/datebook/sessions.py), and `sessions.load()` requires a matching row. This checks logout revocation, not idle or absolute expiration.

## AB-03: Cross-user event access and admin escalation

- **Assumption challenged:** Changing an event ID or sending an admin request could bypass server-side ownership or role checks (R6, R7).
- **Prerequisites:** Fresh seeded `user1` (attacker) and `user2` (victim) accounts. The script reads `user2`'s first event ID from the local database (`4` in this run) and saves its title only in memory. `user1` holds a valid cookie and CSRF token from `GET /calendar`.
- **Requests and steps:** As `user1`, send `GET /events/4`; `POST /events/4` with `title=AUDIT_OVERWRITE&day=2030-01-01&csrf_token=<user1 token>`; `POST /events/4/delete` with `csrf_token=<user1 token>`; then `POST /admin/public-events` with `title=AUDIT_PUBLIC&day=2030-01-01&csrf_token=<user1 token>`. Query the victim event title and count public events named `AUDIT_PUBLIC`.
- **Expected:** 404 for all three foreign-event operations; 403 for the admin request; no data change.
- **Observed:** 404, 404, 404, 403; victim title unchanged; public-event count 0. See `AB-03_access_control` in [results](evidence/attack-cases.json).
- **Outcome and defense:** Blocked. [`owned_event()`](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/datebook/__init__.py) selects by both event ID and authenticated owner ID; mutation SQL repeats the owner constraint. `admin_required()` checks the role read from the database in `load_session()` on every request. A valid CSRF token did not substitute for authorization.

## AB-04: Missing, invalid, and foreign CSRF tokens

- **Assumption challenged:** A forged POST might create an event without the current session's CSRF token (R8).
- **Prerequisites:** Authenticated `user1` and `user2` clients. The `user2` CSRF token is read locally from `GET /calendar`; no token value is published.
- **Requests and steps:** As `user1`, submit `POST /events` three times with form fields `title=AUDIT_CSRF&day=2030-01-01`: first with no `csrf_token`, second with `csrf_token=invalid`, third with `csrf_token=<user2 token>`. Query `SELECT COUNT(*) FROM events WHERE title='AUDIT_CSRF'`.
- **Expected:** Each POST gets 400 and creates no event.
- **Observed:** 400, 400, 400; event count 0. See `AB-04_csrf` in [results](evidence/attack-cases.json).
- **Outcome and defense:** Blocked. The [`load_session()` before-request hook](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/datebook/__init__.py) compares the submitted token with the session-stored token before the create handler runs. This tests server-side token enforcement, not browser Origin or SameSite behavior.

## Scope and follow-up

No vulnerability was demonstrated by these four cases. The results support the named controls on the pinned revision and tested requests only. A copied *live* authenticated cookie was not challenged for replay before revocation; possession of that bearer credential would remain sufficient until it expires. The default localhost HTTP setup leaves the cookie `Secure` flag off as documented by the [target README](https://github.com/landonholl/cs456-calendar-webapp/blob/4ba40958dc5db9776700234f611ba0e73f3db9dc/README.md); that is a deployment limitation, not a demonstrated remote interception.

Recommendations: (1) Require TLS and `COOKIE_SECURE=1` if Datebook is exposed beyond localhost, then verify `Secure` in `Set-Cookie` over HTTPS. (2) Add a regression test that checks every POST route with a missing CSRF token and confirms no state change; this run directly covered `/events` and used valid tokens for other mutations, so broader coverage is still warranted.
