# Contract: Repository Layout and Tooling After Cleanup

**Feature**: [../spec.md](../spec.md) | Requirements: FR-006 to FR-011

## Images (`images/`)

Kept (the rotation, see [data-model.md](../data-model.md)):
`small_bday1.png`, `small_bday2.png`, `small_bday3.png`.

Removed (not referenced anywhere; git history keeps them):
`Happy-Birthday-Balloons-High-Quality-PNG.png`, `Happy-Birthday-Card.jpg`,
`Happy-Birthday4.jpg`, `happybirthday3.jpg`, `small_bday2.jpg`,
`small_bday3.jpg`, `small_bday4.jpg`, `small_bday4.png`.

## `.gitignore` (target content, grouped)

```text
# OS / editor
.DS_Store
.idea/

# Python environment and tool caches
.venv
__pycache__/
.pytest_cache/

# Secrets and personal data - never commit (Constitution II)
.secret.json
.env
birthdays.csv
TEST_birthdays.csv

# Legacy secret caches from the retired Spotify integration - kept ignored
# on purpose, so a leftover token file can't be committed by accident
.cache
.credentials.json
```

Removed: `build/`, `*.spec`, `*.toml`, `Procfile` (retired hosting and
packaging).

## Other files

- `.dockerignore`: deleted (only listed `fly.toml`).
- `.flake8`: `exclude = .venv,__pycache__,.git,.pytest_cache,.specify,.claude`.
  `flake8 .` from the repo root reports 0 findings.
- `deploy/birthday-mailer.service`, `deploy/birthday-mailer.timer`:
  **unchanged** (they match the server).

## Documentation facts that must agree (SC-002)

| Fact | Source of truth | Must match in |
| --- | --- | --- |
| Run time 08:30, catch-up after downtime | `deploy/birthday-mailer.timer` | README |
| Install location `/home/chrigi/birthday_wish_mailer`, user `chris` | `deploy/birthday-mailer.service` | README (systemd + cron sections) |
| Hosting: homeserver, systemd service + timer | `deploy/` | constitution (Principle V, Deployment) |
| Song links: Spotify search URLs, no API, no Spotify secrets | `spotify_links.py`, `config.py` | constitution (Principle II, core stack), README |

## Manual, outside the repository (FR-010)

The owner deletes the stale `.cache` file in the working copy and revokes the
old Spotify developer app credentials in the Spotify dashboard.
