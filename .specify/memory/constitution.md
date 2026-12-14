<!--
Sync Impact Report
==================
Version change: 1.0.2 → 1.0.3 (PATCH: facts added after feature
005-greeting-variety. No principle changes.)
Modified sections:
  - Technology & Data Constraints, core stack: Pixabay API added, used only
    by the owner-run image curation tool (optional `PIXABAY_API_KEY`); the
    daily send path stays offline for images
  - Technology & Data Constraints, email content: texts are discovered from
    `letter_templates/` (regular + milestone with `[AGE]`); images come from
    the owner-approved pool with bundled fallback; pool files and the
    per-recipient greeting history stay untracked
Templates requiring updates: none
Follow-up TODOs: none

Previous report (v1.0.2):
Version change: 1.0.1 → 1.0.2 (PATCH: facts corrected after the homeserver
migration and feature 003-spotify-search-links, via feature
004-project-health-review. No principle changes.)
Modified sections:
  - Principle II: "Spotify API keys" dropped from the example credentials
    (no Spotify secrets exist any more)
  - Principle V: scheduler "(Fly.io)" → "(systemd timer on the homeserver)"
  - Technology & Data Constraints: song links are Spotify search URLs built
    locally (no API); Deployment is the Rocky Linux homeserver via `deploy/`
  - Development Workflow: verification gate uses `./run.sh --test`
Templates requiring updates: none (plan/spec/tasks templates and speckit
skills reference this file generically)
Follow-up TODOs: none

Previous report (v1.0.1):
Version change: 1.0.0 → 1.0.1 (PATCH: Technology & Data Constraints updated
after feature 001-modernize-codebase — Python floor 3.12+, pandas/spotipy
replaced by stdlib csv + direct Spotify Web API calls, dev-deps file added.
No principle changes.)

Previous report (v1.0.0 initial ratification):
Version change: (template, unversioned) → 1.0.0 (initial ratification)
Modified principles: none (initial adoption — all five principles newly defined)
Added sections:
  - Core Principles (I–V)
  - Technology & Data Constraints
  - Development Workflow
  - Governance
Removed sections: none (all template placeholders filled)
Templates requiring updates:
  - .specify/templates/plan-template.md — ✅ no change needed (Constitution Check
    gate is derived dynamically from this file)
  - .specify/templates/spec-template.md — ✅ no change needed (no constitution-
    specific references)
  - .specify/templates/tasks-template.md — ✅ no change needed (no constitution-
    specific references)
  - .claude/skills/speckit-*/SKILL.md — ✅ no change needed (generic references
    to .specify/memory/constitution.md only)
Follow-up TODOs: none
-->

# Birthday Wish Mailer Constitution

## Core Principles

### I. Simplicity First

The project is a small, single-purpose personal tool. Code MUST stay readable and
directly adaptable: prefer plain functions and explicit, step-by-step logic over
frameworks, abstraction layers, or clever one-liners. A slightly verbose solution
that a future reader understands immediately beats a compact one that needs
decoding. New dependencies, services, or architectural layers MUST be justified by
a concrete current need (YAGNI), not by anticipated future requirements.

**Rationale**: The existing codebase deliberately favors clarity (explicit filter
functions, sequential composition). Keeping that bar low is what makes a
maintained-by-one-person tool sustainable.

### II. Secrets and Personal Data Stay Out of the Repo

All credentials (SMTP login and password, sender/BCC addresses) MUST be read
from `.secret.json` (or environment variables) and MUST never be committed.
Recipient data (`birthdays.csv`, `TEST_birthdays.csv`) contains real names, birth
dates, and email addresses of private individuals and MUST remain untracked, as
enforced by `.gitignore` today. No code change may hardcode a credential or a real
recipient address, and personal data MUST NOT appear in committed test fixtures,
documentation, or example output.

**Rationale**: The repository is public-facing; a single leaked credential or
recipient list is irreversible.

### III. Test Mode Before Real Sends (NON-NEGOTIABLE)

Any change that affects email content, template rendering, attachments, or SMTP
delivery MUST be verified by running the app with `--test` (test CSV plus test
recipient from `.secret.json`) and inspecting the received email before the change
runs against the real recipient list. Real recipients MUST never receive an email
produced by unverified rendering code.

**Rationale**: Emails cannot be unsent. The git history (repeated HTML-formatting
fix commits) shows rendering breakage is the most common defect class in this
project.

### IV. Graceful Degradation of Enrichment Content

The core deliverable is the birthday greeting email. Enrichment content (Billboard
chart lookup, Spotify links, images) is optional garnish: failure or
unavailability of any enrichment source (network error, scraping breakage, birth
year before 1958, missing Spotify match) MUST NOT prevent the core greeting from
being sent. Enrichment failures MUST be handled by omitting the extra content, not
by aborting the run.

**Rationale**: A plain "Happy Birthday" that arrives beats a rich email that
doesn't. External scrape targets and APIs break without notice.

### V. Observable Unattended Runs

The app runs unattended on a schedule (systemd timer on the homeserver). Every
run MUST emit output sufficient to reconstruct what happened from logs alone:
which persons matched today's date, which enrichment lookups ran (and their
outcomes), and each mail send with its recipient. Errors MUST be reported with enough context (URL, status
code, person being processed) to diagnose the failure without re-running locally.

**Rationale**: When a scheduled run fails silently, someone's birthday gets
missed; the logs are the only witness.

## Technology & Data Constraints

- **Language**: Python 3.12+ (verified against the newest stable release).
- **Core stack**: stdlib `csv` for recipient data, requests + BeautifulSoup for
  Billboard scraping, Spotify search URLs built locally for song links (no
  API call, no credentials), stdlib `smtplib`/`email.message` for delivery.
  The Pixabay API is used only by the owner-run image curation tool
  (`curate_images.py`, optional `PIXABAY_API_KEY`); sending never contacts
  it. Replacements require justification under Principle I.
- **Dependencies**: runtime deps pinned in `requirements.txt` (each justified in
  README.md); dev-only tools pinned in `requirements-dev.txt`.
- **Data files**: recipient data is CSV with the columns `firstname`, `gender`,
  `email`, `year`, `month`, `day`, `active`; the `active` flag and missing-field
  filtering MUST be respected by any new data consumer.
- **Email content**: German-language templates in `letter_templates/`
  (`letter_*.txt` regular, `milestone_*.txt` for round birthdays) using the
  placeholders `[NAME]`, `[TITLE]`, `[SENDER]` and, for milestones, `[AGE]`.
  Images come from the owner-approved pool recorded in `images/catalog.json`,
  with the bundled `images/small_bday1–3.png` as fallback. Pool image files
  (licence) and the per-recipient greeting history (personal data) MUST
  remain untracked. Generated HTML MUST be valid enough to render correctly
  in common mail clients.
- **Deployment**: Rocky Linux homeserver; systemd service + timer in `deploy/`,
  daily at 08:30 with catch-up after downtime (`Persistent=true`).

## Development Workflow

- **Verification gate**: before deploying, run `./run.sh --test` and confirm
  the test email renders correctly (Principle III).
- **Style**: keep code flake8-clean at the default line length; use `# noqa` only
  for deliberate, isolated exceptions (e.g., long literal HTML strings).
- **Branching**: small fixes may go directly to `main`; multi-file or behavioral
  changes SHOULD go through a feature branch and pull request, as established with
  prior feature work.
- **Spec-driven changes**: new features SHOULD flow through the Spec Kit pipeline
  (`/speckit-specify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`)
  with artifacts under `specs/`.

## Governance

This constitution supersedes ad-hoc habits for all changes to this repository.
Amendments are made by editing `.specify/memory/constitution.md` with a semantic
version bump (MAJOR: principle removal or redefinition; MINOR: new principle or
materially expanded guidance; PATCH: clarification or wording) and an updated Sync
Impact Report comment. The `/speckit-plan` Constitution Check gate MUST evaluate
each feature plan against Principles I–V, and violations MUST be either resolved
or explicitly justified in the plan's Complexity Tracking table. Reviews of pull
requests SHOULD verify compliance, with special weight on Principles II and III,
whose violation is irreversible.

**Version**: 1.0.3 | **Ratified**: 2026-07-14 | **Last Amended**: 2026-12-14
