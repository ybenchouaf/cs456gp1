# Mini Project 2 Verification

Tested commit: 4551fb45e2f138da7e9248b20b75263beb505d87

| Platform | Python | MP2 tests (`pytest tests/mp2 -v`) | Full suite (`pytest -q`, includes MP1) |
|---|---|---|---|
| macOS | 3.13.2 | 64 passed | 96 passed |

Commands (macOS/Linux; on Windows use `.\.venv-mp2\Scripts\python.exe`):

```bash
python3 setup_mp2.py --no-run
./.venv-mp2/bin/python -m pytest tests/mp2 -v
./.venv-mp2/bin/python -m pytest -q
```

| Req | Tests | Result |
|---|---|---|
| R1 | `test_seeded_login_*`, `test_invalid_credentials_*`, `test_r1_*` | Pass |
| R2 | `test_seeded_login_rotates_*`, `test_failed_session_rotation_*`, `test_r2_*` | Pass |
| R3 | `test_authenticated_session_expiry_*`, `test_r3_*` | Pass |
| R4 | `test_logout_revokes_*`, `test_r4_*` | Pass |
| R5 | `test_custom_session_cookie_flags_*`, `test_r5_*` | Pass |
| R6 | `test_note_access_is_owner_only`, `test_anonymous_*`, `test_rejected_writes_*` | Pass |
| R7 | `test_admin_directory_*`, `test_r7_*` | Pass |
| R8 | `test_csrf_rejections_*`, `test_rejected_writes_*`, `test_r8_*` | Pass |

Manual checks (macOS, fresh clone): setup via `python3 setup_mp2.py` — Pass; UI: user1 login, note create/edit/delete, wrong password rejected, admin user list, user2 cannot see user1's note, logout — Pass; curl: session → login → own notes only → admin 403 → logout 204 → notes 401 — Pass.

Limitation: only macOS has been tested; Windows and Linux are not yet verified. Note create/update require SQLite 3.35+ (`RETURNING`)