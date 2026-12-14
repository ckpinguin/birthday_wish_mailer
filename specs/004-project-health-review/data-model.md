# Data Model: Project Health Review

**Feature**: [spec.md](spec.md) | **Date**: 2026-12-14

This feature adds no data. The existing entities (`Recipient`, `AppConfig`,
`ChartEntry`) and the data files (`.secret.json`, `birthdays.csv`,
`TEST_birthdays.csv`) stay as they are. This document lists the rules the new
checks pin down and the two code-level structures that change shape without
changing meaning.

## Routing rule (pinned by FR-001, FR-002)

Input: run mode, `AppConfig.owner_recipient`, `AppConfig.test_recipient`,
`AppConfig.bcc_addr`, a due `Recipient`.

| Mode | Condition | Address used | Run outcome |
| --- | --- | --- | --- |
| real | `owner_recipient` set | `owner_recipient` | send |
| real | `owner_recipient` missing | — | exit 1 before any send |
| test | `test_recipient` set | `test_recipient` | send |
| test | no `test_recipient`, `bcc_addr` set | `bcc_addr` | send |
| test | neither set | — | exit 1 before any send |

**Invariant**: `Recipient.email` never appears in a message's `To`, `Cc` or
`Bcc` header, in any mode. It *does* appear in the subject and the routing box
(spec 002).

**Bcc**: if `bcc_addr` is set, every message (real and test) also carries it as
`Bcc`. This is unchanged behavior; the checks pin it down.

## Run outcome (pinned by FR-003)

These are the run's states from start to finish (no state is stored):

```text
start ──config/CSV error──────────────▶ exit 1 (0 sends)
  │
  ├──mode-specific address missing────▶ exit 1 (0 sends)
  │
  ├──nobody due today─────────────────▶ exit 0 (0 sends)
  │
  └──N due → attempt N sends, one per person, in CSV order
         ├── all succeed ─────────────▶ exit 0
         └── ≥1 fails (others still
             attempted) ──────────────▶ exit 2
```

## Rotation candidates (FR-012)

| Structure | Before | After | Same behavior because |
| --- | --- | --- | --- |
| Template candidates | `TEMPLATE_COUNT = 3` + path built from `randint(1, 3)` | `TEMPLATE_PATHS` = (`letter_templates/letter_1.txt`, `…_2.txt`, `…_3.txt`) + `random.choice` | same 3 files, each equally likely |
| Image candidates | `IMAGE_COUNT = 3` + path built from `randint(1, 3)` | `IMAGE_PATHS` = (`images/small_bday1.png`, `…2.png`, `…3.png`) + `random.choice` | same 3 files, each equally likely |
| Inline image type | always `image/png` | derived from the file extension | all candidates are `.png` → still `image/png` |

**Validation**: every candidate path exists in the repository. The checks
enforce this, so the image cleanup can't remove a file that's in rotation.
