# Quickstart: Validating Greeting Variety

**Feature**: [spec.md](spec.md) | **Date**: 2026-12-14

Run everything from the repo root, with the venv and dev tools installed (see
README).

## Prerequisites

- A free Pixabay account and its API key, added to `.secret.json` as
  `"PIXABAY_API_KEY": "<key>"` (on the Mac for curation, and on the server only
  if you want to use `sync` there).
- `TEST_birthdays.csv` with at least:
  - one person whose birthday is today, born after 1958
  - one person whose birthday is today, born before 1958
  - one person turning 40 today

## 1. Offline checks

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m flake8 .
```

Expected: all pass, including:

- the new checks for `pick`, history, fun facts (test vector in
  [contracts/email-variants.md](contracts/email-variants.md)), milestones, text
  discovery, image-pool fallback and the curation tool (with a fake HTTP
  layer)
- the spec-004 routing and exit-code checks, which stay green

## 2. Build the image pool (US1)

```sh
.venv/bin/python curate_images.py fetch
open images/candidates/review.html          # look at sources and licences
open images/candidates                      # delete unwanted files in Finder
.venv/bin/python curate_images.py approve
```

Expected:

- `fetch` reports N candidates, with person-tagged or oversized ones already
  filtered out
- `approve` reports kept = approved and deleted = rejected, and gives the pool
  size
- repeat the steps until the pool holds at least 30 images (SC-001)
- running `fetch` again offers **none** of the previously rejected IDs
- `git status` shows only `images/catalog.json` changed (pool files are
  ignored)

## 3. Variety in test mode (US1 to US4)

```sh
./run.sh --test      # run 3 times
```

Expected for each mail:
- an image from the pool (the log shows `image=pixabay:<id> <page_url>`)
- a text from the larger pool
- for the person turning 40, a milestone text naming 40
- a P.S. for every person, including the one born before 1958

Across the 3 runs, a person never gets the same image or text twice in a row
(`.greeting_history.test.json` grows; `.greeting_history.json` is untouched).

## 4. Fallbacks

```sh
mv images/pool images/pool.off && ./run.sh --test; mv images/pool.off images/pool
```

Expected: mails go out with a bundled image, and the log warns that the image
pool is empty (SC-006).

Optionally, run the same with the network switched off: the greeting still has
a pool image, and the chart P.S. is replaced by a fun fact.

## 5. Server

```sh
git pull && .venv/bin/python curate_images.py sync
```

Expected: the approved images are downloaded into `images/pool/`. If you'd
rather not put the key on the server, use
`rsync -a images/pool/ <server>:/home/chrigi/birthday_wish_mailer/images/pool/`
from the Mac instead.

## 6. Routing unchanged

Every test mail goes to the test recipient, and the subject and routing box
are unchanged (the spec-004 checks cover this automatically).
