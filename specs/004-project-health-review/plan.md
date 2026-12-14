# Implementation Plan: Project Health Review

**Branch**: `004-project-health-review` | **Date**: 2026-12-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/004-project-health-review/spec.md`

## Summary

A behavior-preserving tidy-up (FR-000). The work, in order:

1. Add offline checks that pin the run's most important invariants (only the
   owner or test recipient is ever addressed, never the birthday person;
   exit codes 0/1/2; a failed send doesn't stop the others; the message's
   MIME structure). Approach: `monkeypatch` at module boundaries plus a fake
   SMTP class (R1–R4).
2. With those in place, make the template/image rotation explicit (tuples +
   `random.choice`) and work out the inline image type from the file instead
   of hard-coding it (R5, R6).
3. Clean the repository: remove 8 unused images, retired ignore rules and
   `.dockerignore`, and scope flake8 to the project (R7–R9).
4. Correct the README (08:30, the real `/home/chrigi` paths) and amend the
   constitution to 1.0.2 (no Fly.io, no Spotify Web API) (R10).

`deploy/` is not touched.

## Technical Context

**Language/Version**: Python ≥ 3.12 (local venv 3.14; unchanged)

**Primary Dependencies**: unchanged. Runtime: `requests`, `beautifulsoup4`.
Dev: `pytest`, `flake8`. The new checks use only pytest's built-in
`monkeypatch`/`tmp_path`; the image-type lookup uses stdlib `mimetypes`.

**Storage**: local files (`.secret.json`, CSVs, templates, images). No format
changes; 8 unused images are deleted.

**Testing**: pytest, offline. New: `tests/test_main.py` (routing, exit codes,
end-to-end routing through a fake SMTP class) and `tests/test_mailer.py`
(message structure, Bcc, image type). Extended: `tests/test_content.py`
(rotation candidates exist). End-to-end check via `./run.sh --test` per
[quickstart.md](quickstart.md).

**Target Platform**: Rocky Linux homeserver (systemd timer 08:30,
`/home/chrigi/birthday_wish_mailer`, user `chris`; unchanged); macOS for
development

**Project Type**: single CLI application, flat module layout (unchanged)

**Performance Goals**: full check suite runs offline in under 10 s (SC-001).
Today: 32 checks in about 1 s.

**Constraints**:

- no change to mail content, recipients, subject, timing, exit codes or
  `deploy/` (FR-000)
- no new dependencies (Principle I)
- checks never open a network connection or send mail (FR-005)
- the `.cache` token file must never become committable (Principle II, R8)

**Scale/Scope**:

- 2 production modules touched: `content.py` (about ±10 lines) and `mailer.py`
  (about +6 lines)
- 2 new test files, 1 extended
- 4 config/doc files edited: `.gitignore`, `.flake8`, `README.md`,
  `constitution.md`
- 9 files deleted: 8 images and `.dockerignore`

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Pre-research | Post-design |
| --- | --- | --- | --- |
| I | Simplicity First | PASS: removes files and dead config; the code change makes the rotation easier to read | PASS: no new deps (stdlib `mimetypes`, pytest built-ins); no production changes just for testability (R1); explicit tuples instead of number-based path building (R6) |
| II | Secrets & personal data out of repo | PASS: fewer stale secret-related leftovers | PASS: `.cache`/`.credentials.json` stay ignored so the stale token can't be committed (R8); test data uses `example.org` addresses only; README names only paths and the account already in the committed unit file |
| III | Test mode before real sends | PASS: `mailer.py`/`content.py` change, so `--test` verification is required | PASS: quickstart steps 0 and 5 compare test mails before and after; the new checks add an automated layer on top of the manual gate |
| IV | Graceful degradation of enrichment | PASS: enrichment logic untouched | PASS: the end-to-end check stubs the chart lookup; an unknown image type becomes a per-person send failure, the same as any other send error (R5), and can't happen with the fixed PNG rotation |
| V | Observable unattended runs | PASS: log lines unchanged | PASS: no logging changes; the exit codes that systemd reports are now pinned by checks (contracts/run-invariants.md) |

**Constitution maintenance**: the constitution is out of date (Fly.io,
Spotify Web API). That's not a violation by this feature; FR-007 fixes it as
a PATCH amendment (R10). Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/004-project-health-review/
├── plan.md               # This file
├── research.md           # Phase 0: decisions R1–R11
├── data-model.md         # Phase 1: routing rule, run outcomes, rotation candidates
├── quickstart.md         # Phase 1: validation steps 0–6
├── contracts/
│   ├── run-invariants.md # exit codes, addressing, MIME structure the checks pin down
│   └── repo-hygiene.md   # target images, .gitignore, .flake8, docs-consistency table
├── checklists/
│   └── requirements.md   # spec quality checklist
└── tasks.md              # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
main.py                   # unchanged
content.py                # TEMPLATE_PATHS / IMAGE_PATHS tuples + random.choice (R6)
mailer.py                 # image MIME type from file extension (R5)
config.py, recipients.py, charts.py, spotify_links.py, run.sh   # unchanged
deploy/                   # unchanged
images/                   # 11 → 3 files (R9)
tests/
├── test_main.py          # NEW: routing, exit-code matrix, end-to-end via fake SMTP class (R1–R3)
├── test_mailer.py        # NEW: MIME structure, Bcc presence, image type (R4, R5)
└── test_content.py       # + rotation candidates exist, 3 each (R6)
.gitignore                # retired rules removed, secret caches kept (R8)
.flake8                   # tooling folders excluded (R7)
.dockerignore             # deleted
README.md                 # schedule + paths corrected (R10)
.specify/memory/constitution.md   # 1.0.1 → 1.0.2 (R10)
```

**Structure Decision**: keep the existing flat single-project layout. New
checks go in `tests/`, one file per module under test, the same convention as
the existing `test_<module>.py` files.

## Implementation Order

1. Create the branch `004-project-health-review`. Do the baseline
   `./run.sh --test` (quickstart step 0).
2. **US1, safety net**: `tests/test_main.py`, `tests/test_mailer.py`. Run
   them against the *unchanged* code; they must pass. Do the mutation check
   (quickstart step 1).
3. **US3, code**: R6 rotation tuples + existence check, R5 image type. The
   existing and new checks stay green.
4. **US3, hygiene**: R9 images, R8 `.gitignore` + `.dockerignore`, R7
   `.flake8`.
5. **US2, docs**: README, constitution 1.0.2.
6. Validation: quickstart steps 1–6, including the after `--test` mail.

## Complexity Tracking

No violations. Nothing to justify.
