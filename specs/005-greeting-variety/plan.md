# Implementation Plan: Greeting Variety

**Branch**: `005-greeting-variety` | **Date**: 2026-12-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/005-greeting-variety/spec.md`

## Summary

Four ways to make greetings more varied, all without touching routing, test
mode or exit codes:

1. **Images (US1)**: an owner-run curation tool (`curate_images.py`) gathers
   birthday images from **Pixabay**, filtered to all ages with a licence that
   needs no attribution. The owner reviews them by deleting rejects in Finder.
   The decisions live in a committed `images/catalog.json`. The image files
   stay out of git because of the licence, and a `sync` command restores them
   on another machine. Sending picks only from the approved local pool and
   falls back to the bundled images.
2. **No repeats (US2)**: a gitignored per-recipient history (last 3
   greetings), with a separate file for test runs. One `pick` rule chooses
   image, text and extra while avoiding recent repeats.
3. **Texts (US3)**: text files are found in the folder, about 8 new regular
   and 3 milestone texts are drafted, and milestone birthdays (18, 30, 40, …)
   get an `[AGE]` text.
4. **Extras (US4)**: three offline fun facts (days lived, weekday of birth,
   next 1000-day mark) alongside the chart songs. Everyone gets a P.S., and a
   fact replaces the chart songs when the lookup fails.

## Technical Context

**Language/Version**: Python ≥ 3.12 (unchanged)

**Primary Dependencies**: unchanged. The curation tool reuses `requests`,
which is already a runtime dependency. Fun facts, history and `pick` use the
stdlib only (`datetime`, `json`, `random`). No image-processing library: the
640 px Pixabay rendition is used as delivered (research R1).

**Storage**: local JSON files:

- `images/catalog.json` (committed)
- `.greeting_history.json` and `.greeting_history.test.json` (gitignored)
- image files in `images/pool/` (gitignored)

See [contracts/data-files.md](contracts/data-files.md).

**Testing**: pytest, offline. New: `tests/test_variety.py` (pick, history),
`tests/test_funfacts.py`, `tests/test_curate_images.py` (with a fake
`requests.get`). Extended: `tests/test_content.py` (text discovery,
milestones, image pool and fallback) and `tests/test_main.py` (history wiring,
test-mode isolation, choice logging; spec-004 invariants still pinned).
End-to-end via `./run.sh --test`, see [quickstart.md](quickstart.md).

**Target Platform**: Rocky Linux homeserver for sending (unchanged). macOS for
curation and development.

**Project Type**: single CLI application with flat modules, plus one owner-run
helper command.

**Performance Goals**: no measurable change to a run, since sending stays
offline for images. Curation: a few dozen downloads per top-up, well within
Pixabay's limit of about 100 requests per minute.

**Constraints**:

- sending never contacts Pixabay (FR-001)
- no attribution line (FR-002)
- images ≤ 500 KB and mail ≤ 1 MB (FR-006, SC-007)
- history and pool images never committed (FR-010, research R2)
- test runs never touch the real history (FR-009)
- spec-004 contracts unchanged (FR-017)

**Scale/Scope**:

- 3 new modules: `variety.py` (about 80 LOC), `funfacts.py` (about 50),
  `curate_images.py` (about 180)
- edits to `content.py`, `main.py` and `config.py` (`PIXABAY_API_KEY`)
- about 11 new text files, 4 new or extended test files
- README section on curation; `.gitignore` additions

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Pre-research | Post-design |
| --- | --- | --- | --- |
| I | Simplicity First | PASS, with justification: new modules and one owner tool, each tied to a spec requirement; no new dependencies | PASS: review by deleting files instead of a UI (R3); one `pick` rule for all three choices (R8); JSON files instead of a database (R7); no image library (R1) |
| II | Secrets & personal data out of repo | ATTENTION: a new API key, and history holds emails | PASS: key in `.secret.json`, optional, curation only; history files gitignored (R7); catalog holds no personal data; licence-restricted images gitignored (R2) |
| III | Test mode before real sends | PASS: content changes, so `--test` verification is required, and new texts are approved through a test mail | PASS: separate test history lets repeated test runs show the no-repeat behaviour without touching real data (R7); quickstart 3–4 gate merging |
| IV | Graceful degradation of enrichment | PASS: images, extras and history are all enrichment | PASS: empty pool → bundled images (R5); unreadable history → empty (R7); chart failure → fun fact (R9); unusable birth date → plain greeting |
| V | Observable unattended runs | PASS: logs must name the choices | PASS: one log line per greeting with text, image (with source URL) and extra, plus fallback warnings ([contracts/email-variants.md](contracts/email-variants.md)) |

**Technology-constraint note**: constitution 1.0.2's core-stack list has no
image repository. Pixabay is an addition used only by the owner-run curation
tool; the daily send path stays as listed. Justification under Principle I:
the spec needs a reputable, all-ages, attribution-free image source (FR-002),
and research R1 found Pixabay to be the only verified option that meets all
three. Follow-up after merging: PATCH amendment 1.0.2 → 1.0.3 adding "Pixabay
API (curation tool only, optional key)" to the core stack. This is not a
violation, so Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/005-greeting-variety/
├── plan.md               # This file
├── research.md           # Phase 0: decisions R1–R10
├── data-model.md         # Phase 1: catalog, texts, extras, history, pick
├── quickstart.md         # Phase 1: validation steps 1–6
├── contracts/
│   ├── curation-cli.md   # curate_images.py commands and review sheet
│   ├── data-files.md     # file layout, JSON shapes, .gitignore, new secret key
│   └── email-variants.md # P.S. wording, milestone texts, log lines
├── checklists/
│   └── requirements.md   # spec quality checklist
└── tasks.md              # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
main.py                   # run(): load/save history (real vs test file), log Choice;
                          #   send_to_person(..., recent) -> Choice
content.py                # text discovery + milestone texts, image-pool candidates
                          #   with bundled fallback, fun-fact P.S. rendering
variety.py                # NEW: pick(options, recent); GreetingHistory load/save
funfacts.py               # NEW: days lived, weekday, next 1000-day mark (German)
curate_images.py          # NEW: fetch / approve / exclude / sync (Pixabay)
config.py                 # + optional PIXABAY_API_KEY
mailer.py, charts.py, recipients.py, spotify_links.py, run.sh, deploy/   # unchanged
letter_templates/
├── letter_1–3.txt        # unchanged
├── letter_4–11.txt       # NEW drafts (owner approves via test mail)
└── milestone_1–3.txt     # NEW, with [AGE]
images/
├── small_bday1–3.png     # bundled fallback (unchanged)
├── catalog.json          # NEW, committed
├── pool/                 # NEW, gitignored
└── candidates/           # NEW, gitignored
tests/
├── test_variety.py       # NEW
├── test_funfacts.py      # NEW
├── test_curate_images.py # NEW
├── test_content.py       # extended
└── test_main.py          # extended (fake send_to_person signature updated)
.gitignore                # + images/pool/, images/candidates/, .greeting_history*.json
README.md                 # + "Image pool" section (curation workflow, sync)
```

**Structure Decision**: keep the flat single-project layout. The curation tool
is a top-level script next to `main.py`, because it shares `config.py` and the
`images/` layout, and the owner runs it the same way.

## Implementation Order

1. **Foundations**: `variety.py` (`pick`, history) and `funfacts.py`, test
   first. Both are pure logic.
2. **US1**: `config.py` key; `curate_images.py` with a fake HTTP layer, test
   first; image-pool selection and fallback in `content.py`; `.gitignore`.
   Then the owner's first curation (quickstart 2).
3. **US2**: wire history into `main.run`/`send_to_person`; test-mode
   isolation; logging.
4. **US3**: text discovery, milestone selection, `[AGE]`; draft texts.
5. **US4**: extra-kind choice, fun-fact P.S., chart fallback.
6. README section, full quickstart, owner's test-mode review of the texts and
   images, then merge. After that, the constitution PATCH amendment.

US2 depends on the foundations. US1, US3 and US4 each work on their own
without history: `pick` with an empty `recent` is plain random choice.

## Complexity Tracking

No violations. Nothing to justify.
