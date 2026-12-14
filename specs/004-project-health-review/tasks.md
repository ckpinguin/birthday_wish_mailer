# Tasks: Project Health Review

**Input**: Design documents from `/specs/004-project-health-review/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R11), data-model.md, contracts/ (run-invariants.md, repo-hygiene.md), quickstart.md

**Tests**: Included. US1 *is* a test feature (FR-001 to FR-005), and US3's code
changes get tests that are written before the change (R5, R6). Every task
keeps FR-000 in mind: no change to mail content, recipients, subject, timing,
exit codes or `deploy/`.

**Organization**: Tasks are grouped by user story so each story is an
independently testable increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)

## Path Conventions

Flat single-project layout at the repository root (`main.py`, `content.py`,
`mailer.py`, `tests/`), as in plan.md. There's no `src/` hierarchy. Run all
commands from the repo root.

---

## Phase 1: Setup

**Purpose**: A clean, attributable starting point and the "before" for SC-003

- [X] T001 Create and switch to branch `004-project-health-review` from `main` (`git switch -c 004-project-health-review`), as in research R11
- [X] T002 Offline baseline at the repo root: `.venv/bin/python -m pytest -q` must report 32 passed. `.venv/bin/python -m flake8 .` must report only the known findings (16 at baseline) in `.specify/scripts/bash/markdown_sections.py` (spec F6). Write down both results.
- [ ] T003 **Owner, manual**: baseline test-mode run (quickstart.md step 0). Make sure `TEST_birthdays.csv` has a row with today's date, then run `./run.sh --test` and keep the received mail as the "before" for SC-003. This sends a mail to the test recipient only.

---

## Phase 2: Foundational (Blocking Prerequisites)

No foundational tasks. Each story stands on the existing code. The only
ordering rule across stories: US3's code changes (T017, T018) must come after
the US1 safety net (see Dependencies).

---

## Phase 3: User Story 1 - A safety net for the "never mail the birthday person" rule (Priority: P1) 🎯 MVP

**Goal**: Offline checks that fail if a real run would ever address a birthday
person, if an exit code changes, if one failed send stops the others, or if
the message structure breaks. No production code changes.

**Independent Test**: The new checks pass against the unchanged code, then
fail when the routing is broken on purpose (T011).

### Tests for User Story 1

- [X] T004 [P] [US1] Create tests/test_main.py with shared helpers (research R1):
  - `make_config(**overrides)` returns an `AppConfig` with `example.org` addresses (`owner@example.org`, `test@example.org`, `bcc@example.org`), so no real address is used (Principle II).
  - `due_person(firstname, email, year)` returns a `recipients.Recipient` whose month/day come from `dt.date.today()`.
  - A pytest fixture uses `monkeypatch` to replace `main.load_config` (returns a config) and `recipients.load_recipients` (returns a given list). It also replaces `main.send_to_person` with a recorder that appends `(person, to_addr)` to a list, or raises for chosen people.
- [X] T005 [US1] In tests/test_main.py, add real-mode routing tests for one person and for two people. `main.run(test_mode=False)` returns 0. Every recorded `to_addr` equals `owner@example.org` and never equals the person's email (data-model.md Routing rule, row "real / owner_recipient set" and the Invariant; FR-001).
- [X] T006 [US1] In tests/test_main.py, add test-mode routing tests. With `test_recipient` set, every `to_addr` is the test recipient. With `test_recipient=None` and `bcc_addr` set, every `to_addr` is the Bcc address (data-model.md Routing rule, test-mode rows; FR-002).
- [X] T007 [US1] In tests/test_main.py, add one test per row of the exit-code table in contracts/run-invariants.md, each asserting the return value and the number of recorded sends (data-model.md Run outcome; research R3; FR-003). The rows:
  - `load_config` raises `ConfigError` → 1, 0 sends
  - `load_recipients` raises `FileNotFoundError` → 1, 0 sends
  - real mode with `owner_recipient=None` → 1, 0 sends
  - test mode with `test_recipient=None` and `bcc_addr=None` → 1, 0 sends
  - nobody due (person dated yesterday) → 0, 0 sends
  - two people, both succeed → 0, 2 sends
  - two people, the first send raises → 2, and the second person is still recorded
- [X] T008 [US1] In tests/test_main.py, add the end-to-end routing test through the real `send_to_person` → `mailer.send_greeting` path (research R2; FR-001, FR-005). Setup:
  - Define a `FakeSMTP` class (context manager; `starttls`/`login` do nothing; `send_message` appends the message to a class-level list) and install it with `monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)`.
  - Stub `charts.fetch_top_three` to return three fixed `ChartEntry` objects, so no network is used.
  - `monkeypatch.chdir` to the repo root, worked out from `Path(__file__).resolve().parent.parent`.
  - Leave `send_to_person` unpatched. Use two due people (born 1950 and 1990, `@example.org` addresses).

  Run `main.run(test_mode=False)`. Assert:
  - it returns 0 and two messages were sent
  - for each message, `To` is `owner@example.org`
  - neither birthday address appears in `To`, `Cc` or `Bcc` (contracts/run-invariants.md Addressing)
  - each subject contains its person's address (spec 002 behavior, unchanged)
- [X] T009 [P] [US1] Create tests/test_mailer.py with message-assembly tests for `mailer.build_message`, using `images/small_bday1.png` (path worked out from the repo root) and `example.org` addresses (research R4; FR-004):
  - the MIME tree matches contracts/run-invariants.md Message structure (`multipart/alternative` → `multipart/related` → `text/html` + `image/png`)
  - the image part has `Content-ID: <birthday-image>` and its bytes equal the file's bytes
  - the HTML part is the given body unchanged
  - `Bcc` is present and correct when `bcc_addr` is set, and absent when it's `None`
  - `From`, `To` and `Subject` are set from the arguments

### Verification for User Story 1

- [X] T010 [US1] Run `.venv/bin/python -m pytest -q`. All old and new tests pass in under 10 s, offline. `git status --short -- '*.py' ':!tests'` shows no production code changes (FR-000).
- [X] T011 [US1] Mutation check (quickstart.md step 1; SC-001):
  1. In main.py `run()`, temporarily change the real-mode branch of `to_addr = test_recipient if test_mode else config.owner_recipient` to `person.email`.
  2. Run pytest and confirm the T005 and T008 tests fail.
  3. Restore with `git checkout -- main.py` and confirm the suite is green again. Don't commit the mutation.

**Checkpoint**: The routing, exit-code and message-structure invariants are pinned. Every later change is guarded.

---

## Phase 4: User Story 2 - Docs and principles describe the project as it is (Priority: P2)

**Goal**: The README and constitution match the committed deployment and the
current integrations (SC-002).

**Independent Test**: quickstart.md step 4 finds 0 contradictions against the
"Documentation facts that must agree" table in contracts/repo-hygiene.md.

### Implementation for User Story 2

- [X] T012 [P] [US2] Update README.md (research R10; FR-006). Leave every other section unchanged.
  - "The timer fires daily at 08:00" → 08:30.
  - In the systemd section, say that the committed unit runs from `/home/chrigi/birthday_wish_mailer` as user `chris`, and that both must be adjusted on another host.
  - Replace the cron example with `30 8 * * * /home/chrigi/birthday_wish_mailer/run.sh >> /home/chrigi/birthday_wish_mailer/mailer.log 2>&1`.
- [X] T013 [P] [US2] Amend .specify/memory/constitution.md from 1.0.1 to 1.0.2, PATCH (research R10; FR-007):
  - Principle II: remove "Spotify API keys" from the example credentials.
  - Principle V: "(Fly.io)" → "(systemd timer on the homeserver)".
  - Technology & Data Constraints, core stack: song links are "Spotify search URLs built locally (no API call, no credentials)".
  - Technology & Data Constraints, Deployment: "Rocky Linux homeserver; systemd service + timer in `deploy/`, daily 08:30 with catch-up (`Persistent=true`)".
  - Development Workflow, verification gate: `./run.sh --test`.
  - Add a new Sync Impact Report entry at the top (1.0.1 → 1.0.2, PATCH, facts only, no principle changes) and keep the earlier reports.
  - Footer: `**Version**: 1.0.2 | **Ratified**: 2026-07-14 | **Last Amended**: 2026-12-14`.
- [X] T014 [US2] Consistency review (quickstart.md step 4; SC-002). Run the quickstart grep over README.md and .specify/memory/constitution.md: matches are allowed only inside the Sync Impact Report history. Then check every row of the contracts/repo-hygiene.md docs table against `deploy/birthday-mailer.timer`, `deploy/birthday-mailer.service`, `config.py` and `spotify_links.py`. The target is 0 contradictions.

**Checkpoint**: The docs can be trusted. Future `/speckit-plan` Constitution Checks run against current facts.

---

## Phase 5: User Story 3 - A tidy repository with a one-command quality check (Priority: P3)

**Goal**: Only files that are used remain, the rotation is explicit, the
image type is derived from the file, and `flake8 .` reports 0 findings
(SC-004, SC-005), with behavior unchanged.

**Independent Test**: quickstart.md steps 2 and 3, plus a green test suite.

### Tests for User Story 3 (write first; T015 and T016 must FAIL before T017/T018)

- [X] T015 [P] [US3] Extend tests/test_content.py (research R6):
  - `content.TEMPLATE_PATHS` equals the tuple of `letter_templates/letter_1.txt`–`letter_3.txt` and `content.IMAGE_PATHS` equals `images/small_bday1.png`–`small_bday3.png`, exactly 3 each (data-model.md Rotation candidates.Template candidates, Rotation candidates.Image candidates).
  - Every candidate exists on disk relative to the repo root. This guards T019.
  - `choose_template_path()` and `choose_image_path()` always return a member of their tuple (sample 50 calls).
- [X] T016 [US3] Extend tests/test_mailer.py (depends on T009; research R5):
  - `build_message` with a `.png` image gives an `image/png` part.
  - With a `tmp_path` file named `x.jpg`, it gives `image/jpeg`.
  - With a `tmp_path` file named `x.txt`, it raises `ValueError`.

  Cite data-model.md Rotation candidates.Inline image type. This task narrows the canonical rule: an unknown or non-image type is an error.

### Implementation for User Story 3

- [X] T017 [US3] Update content.py (data-model.md Rotation candidates.Template candidates, Rotation candidates.Image candidates; research R6; FR-012):
  - Replace `TEMPLATE_COUNT`/`IMAGE_COUNT` with module-level tuples `TEMPLATE_PATHS` and `IMAGE_PATHS` built from `TEMPLATE_DIR`/`IMAGE_DIR`.
  - `choose_template_path()` returns `random.choice(TEMPLATE_PATHS)`; `choose_image_path()` returns `random.choice(IMAGE_PATHS)`.
  - Keep the function names and return types. T015 now passes.
- [X] T018 [US3] Update mailer.py `build_message` (data-model.md Rotation candidates.Inline image type; research R5; FR-012):
  - Work out `maintype, subtype` from `mimetypes.guess_type(image_path)[0]`.
  - Raise `ValueError(f"unsupported image type: {image_path}")` when the type is `None` or doesn't start with `image/`.
  - Pass the derived values to `add_related`, instead of the literal `"image", "png"`. T016 and T009 pass.
- [X] T019 [US3] Remove the 8 unused images with `git rm`, exactly as listed in contracts/repo-hygiene.md, Images: `images/Happy-Birthday-Balloons-High-Quality-PNG.png`, `images/Happy-Birthday-Card.jpg`, `images/Happy-Birthday4.jpg`, `images/happybirthday3.jpg`, `images/small_bday2.jpg`, `images/small_bday3.jpg`, `images/small_bday4.jpg`, `images/small_bday4.png` (research R9; FR-008).
- [X] T020 [P] [US3] Rewrite .gitignore to the target content in contracts/repo-hygiene.md: grouped, with `.cache` and `.credentials.json` **kept** under the legacy-secret-cache comment. Then `git rm .dockerignore`. Afterwards confirm `git status --short` does not list `.cache` as untracked (research R8; FR-009; Principle II).
- [X] T021 [P] [US3] Set `exclude = .venv,__pycache__,.git,.pytest_cache,.specify,.claude` in .flake8 (research R7; FR-011).
- [X] T022 [US3] Verify US3 (quickstart.md steps 2 and 3):
  - `.venv/bin/python -m pytest -q` is green.
  - `.venv/bin/python -m flake8 .` prints nothing and exits 0.
  - `git ls-files images/` lists exactly the 3 rotation PNGs.
  - The `.dockerignore`/`Procfile`/`.toml` grep prints nothing.

**Checkpoint**: The repo is tidy, the style check passes in one command, and the rotation and image type are explicit and covered by tests.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T023 Full offline verification at the repo root: `.venv/bin/python -m pytest -q` (all pass, under 10 s) and `.venv/bin/python -m flake8 .` (0 findings) (SC-001, SC-004).
- [X] T024 Scope check: `git diff main --stat` touches only the files in plan.md's Source Code tree (plus specs/004-project-health-review/). `git diff main -- deploy/ main.py config.py recipients.py charts.py spotify_links.py run.sh requirements.txt` is empty (FR-000; quickstart.md step 6).
- [ ] T025 **Owner, manual**: after-run in test mode (quickstart.md step 5; Constitution III; SC-003). Run `./run.sh --test` and compare with the T003 baseline mail: same recipient, subject format, routing box first, greeting from one of the 3 templates, P.S. for people born 1958 or later, and an inline image from the 3-image rotation. Only the random choice of template and image may differ.
- [ ] T026 **Owner, manual, outside the repo** (FR-010): delete the stale `.cache` file from the working copy and revoke the old Spotify developer app credentials in the Spotify dashboard.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 → T002. T003 can happen any time before the first production change (T017).
- **Foundational (Phase 2)**: none.
- **US1 (Phase 3)**: after Setup.
- **US2 (Phase 4)**: after Setup. Independent of US1 and US3 (docs only).
- **US3 (Phase 5)**: the test tasks T015/T016 and hygiene tasks T019–T021 only need Setup. The code tasks **T017 and T018 need US1 to be complete (T010, T011)**, so the safety net guards them (plan Implementation Order; research R11).
- **Polish (Phase 6)**: after all stories.

### User Story Dependencies

- **US1 (P1)**: none. This is the MVP.
- **US2 (P2)**: none.
- **US3 (P3)**: code changes depend on US1. Cleanups and tooling are independent.

### Within Each User Story

- US1: T004 → T005 → T006 → T007 → T008 (same file, one after another). T009 is in parallel with T004–T008. Then T010 → T011.
- US2: T012 ∥ T013 → T014.
- US3: T015 must fail before T017, and T016 before T018. T019 after T015 exists (the existence guard). T020 ∥ T021. T022 last.

### Parallel Opportunities

- T004 (tests/test_main.py) ∥ T009 (tests/test_mailer.py)
- T012 (README.md) ∥ T013 (constitution.md), and both can run alongside all of US1
- T015 (tests/test_content.py) ∥ T016 (tests/test_mailer.py, after T009)
- T020 (.gitignore/.dockerignore) ∥ T021 (.flake8)

---

## Parallel Example: kickoff after T002

```text
# Different files, no shared state:
Task: T004 [US1] tests/test_main.py helpers and fixture
Task: T009 [US1] tests/test_mailer.py message-structure tests
Task: T012 [US2] README.md schedule and paths
Task: T013 [US2] constitution 1.0.2 amendment
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 (T001–T003).
2. Phase 3 (T004–T011).
3. **Stop and validate**: the mutation check fails the suite, and restoring makes it green. The project's core safety promise is now protected automatically. This alone is worth merging.

### Incremental Delivery

1. US1: the safety net (merge-ready on its own).
2. US2: docs and constitution (merge-ready on its own; no code).
3. US3: cleanup and explicit rotation, guarded by US1.
4. Polish: the after-run mail (T025) is the gate before merging to `main` and doing `git pull` on the server.

---

## Notes

- **[P]** means different files with no dependencies on incomplete tasks.
- T003, T025 and T026 are manual owner steps. T003 and T025 send mail to the test recipient only. T026 happens outside the repository.
- Commit after each phase checkpoint. Never commit the T011 mutation.
- The server needs nothing beyond `git pull`. `deploy/` and `requirements.txt` are unchanged, so no unit reload or venv rebuild is needed.
