# Contract: Data Files

**Feature**: [../spec.md](../spec.md) | Field rules: [../data-model.md](../data-model.md)

## Overview

| Path | Committed | Contains | Written by |
| --- | --- | --- | --- |
| `images/catalog.json` | yes | review decisions; no personal data | `curate_images.py` |
| `images/pool/` | **no** (licence, research R2) | approved image files | `curate_images.py approve` / `sync` |
| `images/candidates/` | **no** | candidates under review, `review.html` | `curate_images.py fetch` |
| `images/small_bday1–3.png` | yes | bundled fallback images (unchanged) | — |
| `letter_templates/letter_*.txt` | yes | regular texts | owner / this feature |
| `letter_templates/milestone_*.txt` | yes | milestone texts with `[AGE]` | owner / this feature |
| `.greeting_history.json` | **no** (personal data) | real-run history | `main.py` |
| `.greeting_history.test.json` | **no** | test-run history | `main.py --test` |

Additions to `.gitignore`: `images/pool/`, `images/candidates/`, and
`.greeting_history*.json`.

## `images/catalog.json`

```json
{
  "version": 1,
  "entries": [
    {
      "id": "pixabay:1234567",
      "page_url": "https://pixabay.com/photos/cake-birthday-...-1234567/",
      "tags": "cake, birthday, candles",
      "licence": "Pixabay Content License",
      "file": "1234567.jpg",
      "query": "birthday cake",
      "status": "approved",
      "reviewed_on": "2026-12-20"
    }
  ]
}
```

Entries are sorted by `id`. Unknown fields are kept as they are.

## `.greeting_history.json`

```json
{
  "anna@example.org": [
    {"date": "2025-03-05", "image": "pixabay:1234567",
     "text": "letter_7.txt", "extra": "fact:weekday"},
    {"date": "2026-03-05", "image": "small_bday2.png",
     "text": "letter_2.txt", "extra": "charts"}
  ]
}
```

- Keys are emails, lower-cased. At most 3 entries per key, newest last.
- `extra` may be `null` when there was no extra.
- If the file can't be read as this shape, it's treated as `{}`, a warning
  is logged, and the next save replaces it.

## `.secret.json` (one new optional key)

| Key | Required | Used by |
| --- | --- | --- |
| `PIXABAY_API_KEY` | no | `curate_images.py fetch` / `sync` only |
