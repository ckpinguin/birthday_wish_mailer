# Data Model: Greeting Variety

**Feature**: [spec.md](spec.md) | **Date**: 2026-12-14

Existing entities (`Recipient`, `AppConfig`, `ChartEntry`) are unchanged,
except that `AppConfig` gains one optional field. The file formats are in
[contracts/data-files.md](contracts/data-files.md).

## AppConfig (extended)

| Field | Type | Rule |
| --- | --- | --- |
| `pixabay_api_key` | `str \| None` | from `.secret.json` key `PIXABAY_API_KEY`. Optional. Only `curate_images.py` needs it; when it's missing, `fetch` and `sync` exit 1 with a clear message, and sending is unaffected |

## CatalogEntry (`images/catalog.json`, committed)

| Field | Type | Rule |
| --- | --- | --- |
| `id` | str | `"pixabay:<numeric id>"`, unique in the catalog |
| `page_url` | str | the image's Pixabay page (FR-003) |
| `tags` | str | Pixabay tags, as returned |
| `licence` | str | always `"Pixabay Content License"` |
| `file` | str | file name inside `images/pool/` (or `images/candidates/` while a candidate), `<numeric id>.<jpg\|png>` |
| `query` | str | the search term that found it (used by the `sync` fallback, research R1) |
| `status` | enum | `candidate`, `approved`, `rejected` or `excluded` |
| `reviewed_on` | str \| null | ISO date of `approve`/`exclude`; `null` while a candidate |

### Status transitions

```text
(new from fetch) ──▶ candidate ──approve, file still present──▶ approved ──exclude──▶ excluded
                         │
                         └──approve, file deleted by owner─────▶ rejected
```

- `fetch` never re-offers an `id` that's already in the catalog, whatever its
  status (FR-001a).
- Only `approved` entries whose file exists can be used in a greeting
  (FR-001, research R5).
- `rejected` and `excluded` are final. Their files are deleted, but their
  catalog entries stay.

## Image candidates at send time

A greeting chooses from the `approved` entries whose `images/pool/<file>`
exists. If there are none, it chooses from the bundled `content.IMAGE_PATHS`
(FR-005). Identity: `pixabay:<id>`, or for a bundled image its file name, e.g.
`small_bday2.png`.

## GreetingText

| Kind | Files | Placeholders | Used when |
| --- | --- | --- | --- |
| regular | `letter_templates/letter_*.txt` (≥ 10, FR-011) | `[TITLE] [NAME] [SENDER]` | the age turning today isn't a milestone |
| milestone | `letter_templates/milestone_*.txt` (≥ 3) | `[TITLE] [NAME] [SENDER] [AGE]` | the age turning today is in `MILESTONES` = {18, 30, 40, 50, 60, 70, 80, 90, 100} (FR-012) |

- Identity: the file name, e.g. `letter_7.txt`.
- Age turning today = `today.year - recipient.year`.
- Validation: after filling, no `[…]` placeholder remains (spec 001 test,
  extended to `[AGE]`).

## ExtraKind

| Kind | Allowed for | Content |
| --- | --- | --- |
| `charts` | birth year ≥ 1958 | top-3 chart songs with Spotify search links (unchanged rendering) |
| `fact:days` | everyone with a usable birth date | days lived as of today |
| `fact:weekday` | everyone with a usable birth date | weekday of birth (German) |
| `fact:next_round` | everyone with a usable birth date | date and number of the next multiple of 1000 days |

- Unusable birth date (not a real date, or in the future) → no extra
  (FR-014 exception).
- If `charts` is chosen and the lookup fails, `pick` runs again over the
  `fact:*` kinds, and the kind actually used is the one recorded (FR-016).
- Wording: [contracts/email-variants.md](contracts/email-variants.md).

## Choice

The value `send_to_person` returns: `image` (identity), `text` (file name),
`extra` (kind used, or `null`). `run()` logs it (FR-018) and appends it to the
history after a successful send.

## GreetingHistory (`.greeting_history.json` / `.greeting_history.test.json`, gitignored)

| Field | Type | Rule |
| --- | --- | --- |
| key | str | recipient email, lower-cased and trimmed |
| value | list of `{date, image, text, extra}` | newest last, at most 3 entries (FR-007) |

- Real runs use `.greeting_history.json`. `--test` runs use only
  `.greeting_history.test.json` (FR-009).
- Missing or unreadable file → empty history, a warning in the log, and the run
  continues.
- Written after each successful send, to a temp file then renamed. Never
  committed (FR-010).

## pick(options, recent) (research R8)

- Input: the options for one dimension (image, text or extra kind) and that
  dimension's values from the person's history (oldest first).
- Output: a random option not in `recent`. If every option is in `recent`, the
  one whose last use is oldest.
- It never returns nothing when options are available.
