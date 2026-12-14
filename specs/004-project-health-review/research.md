# Research: Project Health Review

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-14

Technical Context had no open NEEDS CLARIFICATION items. The deployment-path
question was settled in the spec (the server runs from
`/home/chrigi/birthday_wish_mailer`). The decisions below cover *how* each
requirement can be met without changing behavior (FR-000).

## R1 — Test seam for the run orchestration (FR-001 to FR-003)

- **Decision**: test `main.run()` as it is, replacing pieces at the module
  boundaries with pytest's `monkeypatch`:
  - `main.load_config`, which `main` imports by name
  - `recipients.load_recipients`, which `main` reaches through the module
  - `main.send_to_person`, which records `(person, to_addr)` or raises

  Recipients due today are built from `dt.date.today()` inside the test, so
  production code doesn't need a "today" parameter.
- **Rationale**: no production code changes for testability (FR-000,
  Principle I). `monkeypatch` comes with pytest, so there's no new
  dependency. Patching `send_to_person` puts the routing decision (`to_addr`)
  under test separately from how the content is built.
- **Alternatives considered**: a time-freezing library (rejected: new dev
  dependency for one call); adding a `today` parameter to `run()` (rejected:
  changes a signature with nothing gained, and the tests work without it);
  `unittest.mock.patch` decorators (rejected: `monkeypatch` is shorter and
  undoes itself after each test).
- **Midnight edge**: a test that starts exactly at midnight could build "today"
  on a different day than `run()` sees. That's negligible for a local suite and
  is accepted.

## R2 — End-to-end routing check through the real composition path (FR-001, FR-005)

- **Decision**: add one check that runs `main.run(test_mode=False)` through the
  real `send_to_person` → `mailer.send_greeting`, with only these pieces
  replaced:
  - `mailer.smtplib.SMTP`, by a fake that records each sent message and never
    opens a socket
  - `charts.fetch_top_three`, by a stub that returns fixed entries, so the
    P.S. path runs without network access

  The check asserts that the recipient headers (`To`, `Cc`, `Bcc`) of every
  sent message contain the owner address and never the birthday person's
  address. The birthday person's address is still *expected* in the subject
  and the routing box, as spec 002 requires.
- **Rationale**: the R1 checks prove `run()` picks the right address. This
  check also proves nothing further down the chain replaces it. A test that
  only patches `send_to_person` can't catch that.
- **Working directory**: `send_to_person` reads `letter_templates/` and
  `images/` relative to the CWD, so the check calls `monkeypatch.chdir` on the
  repo root (worked out from `__file__`).
- **Alternatives considered**: a local SMTP debug server (rejected: sockets,
  timing, more code); only checking `build_message` (rejected: doesn't cover
  the routing decision in `run()`).

## R3 — Exit-code matrix (FR-003)

- **Decision**: one test per row of the exit-code table in
  [contracts/run-invariants.md](contracts/run-invariants.md): config error,
  unreadable CSV, real mode without `OWNER_RECIPIENT`, test mode without
  `TEST_RECIPIENT`/`BCC_ADDR`, nothing due, all sent, partial failure. Each
  test also asserts how many sends were attempted (0 for the startup failures
  and for "nothing due").
- **Rationale**: the exit codes are documented in `main.py`'s docstring and the
  README, and systemd relies on them. Nothing checks them today.

## R4 — Message assembly check (FR-004)

- **Decision**: call `mailer.build_message` directly with a test `AppConfig`
  and a real rotation image. Assert:
  - the HTML body is present unchanged
  - there's exactly one inline image part with `Content-ID: <birthday-image>`
    and type `image/png`
  - the HTML refers to `cid:birthday-image`
  - `Bcc` is present only when `bcc_addr` is set
- **Rationale**: this covers the multipart structure that mail clients depend
  on. Rendering breakage is the most common defect in this project
  (constitution, Principle III rationale).

## R5 — Inline image type derived from the file (FR-012)

- **Decision**: in `mailer.build_message`, work out maintype/subtype from the
  file extension with the stdlib `mimetypes.guess_type`. If the type can't be
  worked out or isn't `image/*`, raise `ValueError`. `run()` already counts
  that as a per-person send failure.
- **Rationale**: no new dependency. For all three rotation PNGs the result is
  still `image/png`, so the MIME structure is byte-for-byte the same
  (FR-000). Only the source of the value changes.
- **Alternatives considered**: sniffing magic bytes (`imghdr` was removed in
  Python 3.13; a hand-written check is more code than it's worth); keeping
  `png` hard-coded (rejected by FR-012).

## R6 — Explicit template/image candidates (FR-012)

- **Decision**: replace `TEMPLATE_COUNT`/`IMAGE_COUNT` and the `randint`
  path-building with two module-level tuples that list the candidate paths
  (`TEMPLATE_PATHS`: `letter_1–3.txt`; `IMAGE_PATHS`: `small_bday1–3.png`),
  and pick with `random.choice`. Add a check that each candidate exists on disk
  and that each set has exactly three entries.
- **Rationale**: a reader sees the full rotation in one place. Every
  candidate is still picked with equal probability, so behavior is the same.
  The existence check also guards the image cleanup (R9): removing an image
  that's in use would fail the suite.
- **Alternatives considered**: picking whatever is in the folders (deferred in
  the spec: it would add `small_bday4.png` to the rotation, a behavior change).

## R7 — Style-check scope (FR-011)

- **Decision**: extend `.flake8`'s `exclude` to
  `.venv,__pycache__,.git,.pytest_cache,.specify,.claude`.
- **Rationale**: `.specify/` and `.claude/` are third-party tooling that the
  spec-kit installer controls. Reformatting them would be overwritten on the
  next upgrade. After the change, `flake8 .` from the repo root covers exactly
  the app and its tests.

## R8 — Ignore rules (FR-009, Principle II)

- **Decision**: remove `*.toml`, `Procfile`, `*.spec`, `build/` and the
  `.dockerignore` file. **Keep** `.cache` and `.credentials.json`, grouped
  under a comment saying they're legacy secret caches that stay ignored on
  purpose.
- **Rationale**: the removed rules belong to retired hosting/packaging and
  could hide legitimate files (e.g. a future `pyproject.toml`). The two kept
  rules hide nothing legitimate, and they protect a secret: the stale `.cache`
  token still sits in the owner's working copy. If the rule went away first,
  `git add .` would offer the token for a commit. Principle II (irreversible
  leaks) outweighs tidiness here.

## R9 — Unused images (FR-008)

- **Decision**: `git rm` these 8 files: `Happy-Birthday-Balloons-High-Quality-PNG.png`,
  `Happy-Birthday-Card.jpg`, `Happy-Birthday4.jpg`, `happybirthday3.jpg`,
  `small_bday2.jpg`, `small_bday3.jpg`, `small_bday4.jpg`, `small_bday4.png`.
- **Rationale**: none of them is referenced by code, docs or tests (confirmed by
  searching the repo). Git history keeps them. The R6 existence check makes sure
  `small_bday1–3.png` stay.

## R10 — Documentation and constitution (FR-006, FR-007)

- **Decision (README)**:
  - timer time → 08:30
  - setup section names the committed install location
    `/home/chrigi/birthday_wish_mailer` and run-as user `chris`, and still says
    to adjust them for another host
  - cron line → `30 8 * * *` with the same paths

  Content and workflow sections stay unchanged.
- **Decision (constitution)**: PATCH amendment 1.0.1 → 1.0.2, made by editing
  `.specify/memory/constitution.md` directly, with a new Sync Impact Report
  entry. The edits:
  - Principle II: drop "Spotify API keys" from the example secrets
  - Principle V: "(Fly.io)" → "(systemd timer on the homeserver)"
  - Technology & Data Constraints:
    - core stack: song links are Spotify *search URLs built locally, no API*
    - Deployment line: homeserver, systemd service + timer in `deploy/`
  - Development Workflow verification gate: `./run.sh --test`

  None of these changes what a principle requires; they only correct facts.
  Under the constitution's own rule that makes it a PATCH (the same kind of
  bump as 1.0.0 → 1.0.1).
- **Alternatives considered**: running `/speckit-constitution` (rejected as
  overkill: no principle changes; a direct edit with the Sync Impact Report is
  allowed by Governance).

## R11 — Branch and verification order

- **Decision**: implement on a branch `004-project-health-review`. The setup
  script reported this name but didn't create the branch; it's created when
  implementation starts. Order: safety net first (US1). Then the code
  refactor (R5, R6), so the new checks guard it. Then hygiene and docs. A
  test-mode run before the first change and after the last one gives the
  SC-003 comparison.
- **Rationale**: the constitution's Development Workflow says multi-file
  changes SHOULD go through a feature branch, and Principle III requires
  `--test` verification because `mailer.py` changes (even though the output is
  identical).
