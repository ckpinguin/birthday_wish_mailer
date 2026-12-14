# Tasks: Greeting Variety

**Input**: Design documents from `/specs/005-greeting-variety/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R10), data-model.md,
contracts/ (curation-cli.md, data-files.md, email-variants.md), quickstart.md

**Tests**: Included. plan.md's Testing section requires offline pytest
coverage for every new module, and the spec-004 invariants (routing, exit
codes, MIME structure) must stay pinned (FR-017).

**Organization**: Tasks are grouped by user story. `pick` is foundational
because every story chooses something with it. Each story is an
independently testable increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US4)

## Path Conventions

Flat single-project layout at the repository root (`main.py`, `content.py`,
`variety.py`, `funfacts.py`, `curate_images.py`, `tests/`), as in plan.md. Run
all commands from the repo root. **Never read `.secret.json`.** Only the owner
edits it (T016).

---

## Phase 1: Setup

- [X] T001 Create and switch to branch `005-greeting-variety` from `main` (`git switch -c 005-greeting-variety`). The uncommitted `specs/005-greeting-variety/` and `.specify/feature.json` come along.
- [X] T002 Baseline at the repo root: `.venv/bin/python -m pytest -q` (56 passed) and `.venv/bin/python -m flake8 .` (no output). Write down both results.
- [X] T003 [P] Add `images/pool/`, `images/candidates/` and `.greeting_history*.json` to .gitignore. Put the pool and candidates lines under a comment saying the files are licence-restricted (Pixabay, not committed) and the history line in the personal-data group (contracts/data-files.md; research R2, R7).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The `pick` rule that every story uses to choose image, text and extra.

- [X] T004 [P] Create tests/test_variety.py with `pick` tests (data-model.md pick(options, recent)):
  - With an empty `recent`, the result is always one of `options`.
  - Options in `recent` are never chosen while others are free; check over 200 calls with a 3-option pool and 1–2 in `recent`.
  - When every option is in `recent`, the result is the one that appears earliest (oldest use), e.g. `pick(["a","b"], ["b","a"])` returns `"b"`.
  - A one-option pool always returns that option.
  - `recent` entries that aren't in `options` are ignored.
- [X] T005 Create variety.py with `pick(options, recent)` as in research R8. Use `random.choice` among options not in `recent`; otherwise return the option whose last index in `recent` is lowest. Make T004 pass.

**Checkpoint**: `pick` is ready. An empty history makes it plain random choice, so US1, US3 and US4 can proceed without US2.

---

## Phase 3: User Story 1 - A fresh, safe birthday image from a trusted free collection (Priority: P1) 🎯 MVP

**Goal**: An owner-approved pool of Pixabay birthday images, built with a
curation tool and used offline when sending, with the bundled images as
fallback.

**Independent Test**: Curate a pool, generate test greetings with the network
off, and confirm that only approved images appear. With the pool removed,
bundled images are used and the fallback is logged.

### Tests for User Story 1

- [X] T006 [P] [US1] Extend tests/test_config.py: `PIXABAY_API_KEY` present → `AppConfig.pixabay_api_key` set; absent → `None`, with no error, because it isn't in `REQUIRED_KEYS` (data-model.md AppConfig.pixabay_api_key).
- [X] T007 [P] [US1] Create tests/test_curate_images.py, working in `tmp_path` (`monkeypatch.chdir`, an `images/` folder) with a fake `requests.get` that returns Pixabay-style JSON (`hits` with `id`, `pageURL`, `tags`, `webformatURL`, `imageSize`) and image bytes (contracts/curation-cli.md; data-model.md CatalogEntry.id, .page_url, .tags, .licence, .file, .query, .status, .reviewed_on and Status transitions). Cover:
  - (a) `fetch` drops hits with a person tag, files over 500 KB, non-JPEG/PNG files and IDs already in the catalog (any status), per research R4.
  - (b) Each fetched hit gets a `candidate` entry, its file and a `review.html` linking its `page_url`.
  - (c) `fetch` sends `safesearch=true` and the key.
  - (d) `approve`: files still present become `approved` and move to `images/pool/`; missing files become `rejected`. `reviewed_on` is set and `review.html` is removed.
  - (e) A second `fetch` never re-offers rejected IDs.
  - (f) `exclude 123` / `exclude pixabay:123`: an approved entry becomes `excluded` and its file is deleted. Unknown IDs exit 1.
  - (g) `sync` re-downloads approved entries whose pool file is missing.
  - (h) `fetch`/`sync` without a key exit 1 and make no request.
  - (i) The catalog is written sorted by `id`.
- [X] T008 [P] [US1] Extend tests/test_content.py with image-pool selection (data-model.md "Image candidates at send time"; research R5). Use a `tmp_path` catalog and pool:
  - Only `approved` entries with an existing file are candidates; `candidate`, `rejected` and `excluded` entries never are.
  - The identity is `pixabay:<id>`.
  - With no catalog, or an empty pool, the bundled `IMAGE_PATHS` are used, with file-name identities, and a fallback flag is returned.
  - Adapt spec 004's `test_choosers_only_return_candidates` and the `IMAGE_PATHS` tests to the new chooser. Keep the check that the bundled images exist.

### Implementation for User Story 1

- [X] T009 [US1] Add the optional field `pixabay_api_key` to `AppConfig` in config.py, read from `data.get("PIXABAY_API_KEY")` (data-model.md AppConfig.pixabay_api_key). Make T006 pass.
- [X] T010 [US1] Create curate_images.py, part 1, the offline commands (data-model.md CatalogEntry.id, .file, .status, .reviewed_on and Status transitions; contracts/curation-cli.md):
  - Paths: `CATALOG = images/catalog.json`, `POOL = images/pool`, `CANDIDATES = images/candidates`.
  - `load_catalog()` / `save_catalog()`: version 1, entries sorted by `id`, atomic temp-file-and-rename write, unknown fields kept (contracts/data-files.md).
  - `approve()` and `exclude(id)`.
- [X] T011 [US1] curate_images.py, part 2, `fetch`. Use the built-in search terms from contracts/curation-cli.md and `requests.get("https://pixabay.com/api/", params={key, q, image_type, safesearch: "true", min_width: 600, per_page})` with the timeout pattern from charts.py. Then:
  - Apply the R4 pre-filters before downloading. Check the downloaded size again (≤ 500 KB).
  - Save the file as `<id>.<ext>`.
  - Add a `candidate` entry with `page_url`, `tags`, `licence = "Pixabay Content License"` and `query` (data-model.md CatalogEntry.page_url, .tags, .licence, .query).
  - Write `review.html`: an HTML-escaped card per candidate with the image, file name, tags, a "Quelle: Pixabay" link and the licence, plus the instructions at the top.
  - Print the counts.
- [X] T012 [US1] curate_images.py, part 3, `sync` and the CLI. `sync` looks up each missing approved entry with `params={key, id}` and downloads its `webformatURL`. If the `id` lookup returns no hit, fall back to re-running the entry's `query` and matching by ID (research R1, "To check"). Exit codes follow contracts/curation-cli.md: `main(argv)` uses argparse subcommands `fetch [--per-term N]`, `approve`, `exclude ID` and `sync`, and loads the key via `config.load_config()`. Make T007 pass.
- [X] T013 [US1] In content.py, add `image_candidates()`, which returns `(list of (identity, path), used_fallback)`. It reads `images/catalog.json` (approved, file exists) and otherwise uses the bundled `IMAGE_PATHS` (research R5). Then replace `choose_image_path()` with `choose_image(recent) -> (identity, path)`, which uses `variety.pick` over the identities. Make T008 pass.
- [X] T014 [US1] Update `send_to_person` in main.py to use `content.choose_image([])` (history comes in US2). Logging:
  - once per run: `image pool: <n> approved image(s) available`, or the fallback warning (contracts/email-variants.md, log lines)
  - per greeting: the chosen image's identity, plus `page_url` for pool images

  The spec-004 tests in tests/test_main.py stay green.
- [X] T015 [P] [US1] Add an "Image pool" section to README.md covering:
  - getting a free Pixabay API key and adding `PIXABAY_API_KEY` to `.secret.json` (optional, curation only)
  - the fetch → review in Finder → approve workflow, and `exclude`
  - why the image files aren't committed (licence)
  - `sync` on the server, or the `rsync` alternative (quickstart.md step 5)
- [X] T016 [US1] **Owner, manual**: add `PIXABAY_API_KEY` to `.secret.json` on the Mac. Run quickstart.md step 2 until the pool holds at least 30 approved images (SC-001). Then move one pool file away and run `curate_images.py sync` to confirm that the live `id` lookup works (research R1, "To check"). Commit `images/catalog.json`.

**Checkpoint**: Greetings show approved Pixabay images, and the fallback works. This MVP can be merged on its own.

---

## Phase 4: User Story 2 - No déjà vu: the same person doesn't get the same mail twice in a row (Priority: P2)

**Goal**: A per-recipient history steers image, text and extra away from
recent repeats. Test runs are isolated.

**Independent Test**: Three simulated consecutive years for the same person
give no repeated image or text. Test runs touch only the test history file.

### Tests for User Story 2

- [X] T017 [P] [US2] Extend tests/test_variety.py with `GreetingHistory` tests (data-model.md GreetingHistory.key, GreetingHistory.value; research R7):
  - A missing file loads as empty.
  - A corrupt or wrong-shape file loads as empty and logs a warning (use `caplog`).
  - `recent(email)` is case- and whitespace-insensitive and returns the image, text and extra lists, oldest first.
  - `record(email, choice, date)` keeps only the last 3 entries, newest last.
  - `save()` round-trips and leaves no temp file behind.
- [X] T018 [US2] Extend tests/test_main.py:
  - Update the `harness` fake to `fake_send_to_person(person, config, to_addr, recent)`, returning a `Choice`.
  - Point the history paths at `tmp_path` with `monkeypatch.setattr` on the variety.py file constants.
  - Real runs write only the real history file; `--test` runs write only the test file, and the real file stays byte-identical (FR-009).
  - A failed send isn't recorded, and the other person is (FR-008/FR-017).
  - The `recent` passed for a person matches their stored history.
  - Each greeting logs `greeting for <name>: text=… image=… extra=…` (FR-018).
  - In the spec-004 end-to-end test (`test_real_run_end_to_end_addresses_owner_only`), redirect the history files to `tmp_path` **before** `main.run`. It runs from the repo root and must not create `.greeting_history.json` there.
  - All spec-004 routing and exit-code assertions stay unchanged.

### Implementation for User Story 2

- [X] T019 [US2] Add the following to variety.py (data-model.md GreetingHistory.key, GreetingHistory.value, Choice; research R7). Make T017 pass.
  - `HISTORY_FILE = Path(".greeting_history.json")` and `HISTORY_TEST_FILE = Path(".greeting_history.test.json")`
  - a `Choice` dataclass with `image`, `text` and `extra` (`str | None`)
  - a `GreetingHistory` class with `load(path)`, `recent(email)`, `record(email, choice, date)` (keeps 3) and `save()` (atomic)
- [X] T020 [US2] Wire the history into main.py. Make T018 pass.
  - `run()` loads `HISTORY_TEST_FILE` in test mode and `HISTORY_FILE` otherwise.
  - It passes `history.recent(person.email)` to `send_to_person(person, config, to_addr, recent)`.
  - After a successful send it calls `record` and then `save`, and logs the Choice line.
  - `send_to_person` uses the recent images in `content.choose_image(recent.images)` and returns a `Choice`; the text and extra fields stay as they are until US3/US4 fill them.

**Checkpoint**: Repeats are avoided across runs, and test runs leave the real history untouched.

---

## Phase 5: User Story 3 - More texts, and special words for milestone birthdays (Priority: P3)

**Goal**: At least 10 regular German texts, found from the folder, and
milestone texts with `[AGE]` for 18, 30, 40, ….

**Independent Test**: A 40-year-old gets a milestone text naming 40, and a
34-year-old gets a regular text from a pool of at least 10.

### Tests for User Story 3

- [X] T021 [P] [US3] Extend tests/test_content.py (data-model.md GreetingText, regular and milestone rows):
  - `regular_text_paths()` finds every `letter_templates/letter_*.txt`, sorted, and there are at least 10.
  - `milestone_text_paths()` finds at least 3, each containing `[AGE]`.
  - `is_milestone(age)` is true exactly for `MILESTONES`.
  - `choose_text(person, today, recent)` returns a milestone path for age 40 and a regular one for age 34.
  - `fill_placeholders(..., age=40)` replaces `[AGE]`.
  - For **every** template file and both genders, no `[…]` placeholder remains after filling.
  - Replace spec 004's fixed `TEMPLATE_PATHS` test with the discovery tests.

### Implementation for User Story 3

- [X] T022 [US3] In content.py, replace `TEMPLATE_PATHS`/`choose_template_path` with `regular_text_paths()`, `milestone_text_paths()`, `MILESTONES = {18, 30, 40, 50, 60, 70, 80, 90, 100}`, `is_milestone(age)` and `choose_text(person, today, recent) -> Path` (via `variety.pick` over file names). Also extend `fill_placeholders` with an optional `age` for `[AGE]` (data-model.md GreetingText; research R6). Make T021's logic tests pass.
- [X] T023 [P] [US3] Draft letter_templates/letter_4.txt to letter_11.txt: 8 German texts with Swiss spelling (ss, no ß) in distinct tones. At least: warm, funny, short and crisp, poetic, nostalgic, adventurous, cosy, cheeky. Each follows the existing layout (`[TITLE] [NAME],`, body, closing, `[SENDER]`) and fits all ages and both genders (FR-011, FR-013).
- [X] T024 [P] [US3] Draft letter_templates/milestone_1.txt to milestone_3.txt: 3 German milestone texts using `[AGE]` (e.g. "Zum [AGE]. Geburtstag …"), with the same layout and spelling rules. They must read well for 18 and for 90 alike (FR-012).
- [X] T025 [US3] In main.py `send_to_person`, choose the text with `content.choose_text(person, today, recent.texts)`. Pass the age to `fill_placeholders` for milestones, and set `Choice.text` to the file name. tests/test_main.py stays green.

**Checkpoint**: 11 regular texts and 3 milestone texts, chosen without recent repeats.

---

## Phase 6: User Story 4 - An "on your birthday" extra for everyone (Priority: P4)

**Goal**: Everyone gets a P.S., either chart songs or a German fun fact. The
kind varies over the years, and a fact replaces failed chart lookups.

**Independent Test**: Greetings for someone born in 1950 and someone born in
1990 both carry an extra. A simulated chart failure gives a fact.

### Tests for User Story 4

- [X] T026 [P] [US4] Create tests/test_funfacts.py (data-model.md ExtraKind, `fact:*` rows; contracts/email-variants.md). The test vector is born 1990-03-05, today 2026-12-14:
  - `days_lived` gives 13433, formatted `13'433`.
  - `weekday_of_birth` gives `Montag`.
  - `next_round_day` gives 14000 on 03.07.2028.
  - Numbers under 1000 have no separator.
  - When today is exactly a multiple of 1000 days, the result is the next multiple.
  - An unusable birth date (e.g. 30.02., or a future year) gives `None` for every fact.
  - Weekday names don't depend on the locale.
- [X] T027 [P] [US4] Extend tests/test_content.py: `render_fact_postscript(kind, birth, today)` produces the exact German sentences from contracts/email-variants.md, wrapped in `<p>`, HTML-escaped, with `P.S. Wusstest du?`. The chart P.S. rendering stays byte-identical to today.
- [X] T028 [US4] Extend tests/test_main.py, using the harness and a stubbed `charts.fetch_top_three`:
  - Someone born in 1950 is never offered `charts`, and their Choice has a `fact:*` extra.
  - When `charts` is picked and the lookup raises `ChartsError`, a `fact:*` kind is used and recorded, and the log says `charts unavailable - using <kind> instead`.
  - Every greeting's `Choice.extra` is set when the birth date is valid (FR-014, FR-016).

### Implementation for User Story 4

- [X] T029 [US4] Create funfacts.py with `birth_date(person) -> date | None`, `days_lived`, `weekday_of_birth` (fixed German list), `next_round_day -> (n, date)` and `format_number(n)` (apostrophe thousands separator) (data-model.md ExtraKind; research R9). Make T026 pass.
- [X] T030 [US4] In content.py, add `render_fact_postscript(kind, birth, today) -> str` as in contracts/email-variants.md. Make T027 pass.
- [X] T031 [US4] In main.py, add extra-kind selection. Make T028 pass.
  - The allowed kinds are `fact:days`, `fact:weekday` and `fact:next_round`, plus `charts` only for people born in 1958 or later. Choose with `variety.pick(allowed, recent.extras)`.
  - For `charts`, use the existing `gather_chart_entries` and `render_postscript`. If that yields no entries, re-pick among the fact kinds and log it.
  - An unusable birth date means no extra, and the extra is `None`.
  - Set `Choice.extra` to the kind actually used.

**Checkpoint**: All four stories work together.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T032 [P] Add a variety simulation to tests/test_variety.py (SC-003): 10 recipients, 3 consecutive years, 30 image identities and 11 text names, using `pick` and `GreetingHistory` in `tmp_path`. Assert 0 cases where a recipient's image or text repeats their previous year's.
- [X] T033 [P] Add a mail-size test to tests/test_mailer.py (SC-007, FR-006): build a full message with a 500 KB fake JPEG in `tmp_path` and assert the serialized message (`bytes(message)`) is under 1 MB.
- [X] T034 Full offline verification: `.venv/bin/python -m pytest -q` (all pass) and `.venv/bin/python -m flake8 .` (0 findings). Then a scope check: `git diff main -- mailer.py charts.py recipients.py spotify_links.py run.sh deploy/ requirements.txt` is empty (plan.md, unchanged files).
- [X] T035 Amend .specify/memory/constitution.md from 1.0.2 to 1.0.3, PATCH: add "Pixabay API for the owner-run image curation tool only (optional `PIXABAY_API_KEY`; sending stays offline)" to the Technology & Data Constraints core stack, with a new Sync Impact Report entry and the footer date (plan.md, technology-constraint note).
- [ ] T036 **Owner, manual**: run quickstart.md steps 3 and 4, each test mode three times, plus the fallback run. Read every new text in the mails. **Merging means the drafts from T023/T024 are approved** (FR-011). Rewrite or delete any you don't like.
- [ ] T037 **Owner, manual**: after merging, deploy to the server with `git pull` and then `curate_images.py sync` (needs the key there), or use the `rsync` alternative (quickstart.md step 5).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup**: T001 → T002. T003 can follow T001 at any time.
- **Foundational**: T004 → T005. Blocks every story.
- **US1**: after Foundational. The owner's T016 needs T009–T013.
- **US2**: after Foundational. T020 changes `send_to_person`'s signature, so do it after T014 if US1 is in progress, since both touch main.py.
- **US3, US4**: after Foundational. Their main.py tasks (T025, T031) come after T020, because they fill fields of the `Choice` that T020 introduces.
- **Polish**: after the stories it measures. T032 needs T019; T036 needs every story.

### Story Dependencies

- US1: none beyond `pick`. **MVP.**
- US2: none beyond `pick`. Gives US1, US3 and US4 their "no repeats" behaviour.
- US3 and US4: their content and fact logic (T021–T024, T026, T027, T029, T030) is independent. Their main.py wiring (T025, T031) needs T020.

### Within Each Story

Tests come before implementation (T006/T007/T008 → T009–T013; T017/T018 → T019/T020; T021 → T022; T026/T027/T028 → T029–T031). Tasks that touch the same file run one after another: content.py (T013, T022, T030), main.py (T014, T020, T025, T031) and curate_images.py (T010 → T011 → T012).

### Parallel Opportunities

- T003 ∥ T004
- T006 ∥ T007 ∥ T008 (three different test files)
- T015 (README) alongside T009–T013
- T023 ∥ T024 (text drafts) alongside any code task
- T026 ∥ T027, and funfacts.py (T029) alongside US1/US2 work
- T032 ∥ T033

---

## Parallel Example: after Phase 2

```text
Task: T007 [US1] tests/test_curate_images.py
Task: T017 [US2] GreetingHistory tests in tests/test_variety.py
Task: T023 [US3] draft letter_4–11.txt
Task: T026 [US4] tests/test_funfacts.py
```

---

## Implementation Strategy

### MVP First (US1)

1. Phases 1–2, then Phase 3.
2. The owner curates at least 30 images (T016) and checks a test mail.
3. **Stop and validate**: more images, offline sending, and a working fallback. Merge-ready on its own.

### Incremental Delivery

1. US1 images, then US2 history (repeats disappear), then US3 texts, then US4 extras.
2. Each step keeps the full suite green and is merge-ready.
3. The final gate before merging is T036, the owner's test-mode review. It's also how the drafted texts get approved.

---

## Notes

- T016, T036 and T037 are manual owner steps. They need the Pixabay key, which only the owner puts into `.secret.json`.
- Curation-tool tests never touch the network or the real `images/` folder (`tmp_path` plus a fake `requests.get`).
- No test may create `.greeting_history*.json` in the repo root (T018).
- Commit after each phase checkpoint.
