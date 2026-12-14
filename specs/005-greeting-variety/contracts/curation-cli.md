# Contract: Image Curation Tool

**Feature**: [../spec.md](../spec.md) | Requirements: FR-001a, FR-002 to FR-004, FR-006

`curate_images.py` is run by the owner from the repo root with the project
venv. Typical use is `.venv/bin/python curate_images.py <command>`. It never
sends mail, and it is never started by the daily timer.

## Commands

| Command | Network | What it does | Exit |
| --- | --- | --- | --- |
| `fetch [--per-term N]` | yes (needs `PIXABAY_API_KEY`) | For each search term in the built-in list (`birthday cake`, `birthday balloons`, `birthday candles`, `birthday gift`, `confetti`, `birthday flowers`), queries Pixabay (`safesearch=true`, `image_type` photo or illustration, `min_width=600`, up to N new results per term, default 10). Applies the pre-filters (research R4) and downloads each survivor's 640 px rendition to `images/candidates/`. Adds a `candidate` entry to the catalog and writes `images/candidates/review.html`. Prints how many were fetched, filtered and skipped. | 0 ok; 1 key missing or API error |
| `approve` | no | Every `candidate` whose file is still in `images/candidates/` becomes `approved` and is moved to `images/pool/`. Every `candidate` whose file is gone becomes `rejected`. Sets `reviewed_on`, removes `review.html`, and prints the counts and the pool size. | 0 |
| `exclude <id>` | no | Sets an `approved` entry to `excluded` and deletes its pool file. `<id>` is `pixabay:<n>` or just `<n>`. | 0 ok; 1 unknown or not approved |
| `sync` | yes (needs key) | Downloads every `approved` entry whose pool file is missing, looking it up again by ID. Prints the counts. | 0 ok; 1 key missing; 2 some downloads failed |

## Review sheet (`images/candidates/review.html`)

This is a static, read-only page with one card per candidate:

- the image (relative path)
- the file name
- the tags
- a link to `page_url` ("Quelle: Pixabay")
- the licence name

At the top, it gives the instructions: "Delete the files you don't want in
Finder, then run `approve`."

## Guarantees

- `fetch` never downloads an ID that's already in the catalog (FR-001a).
- No entry becomes `approved` without the owner keeping its file through a
  review (FR-001a).
- The catalog is written atomically (temp file and rename), and stays sorted by
  `id` so diffs are readable.
- No personal data goes into any file the tool writes.
