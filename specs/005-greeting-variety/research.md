# Research: Greeting Variety

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-14

The only open spec question (where images come from) was settled on
2026-12-14: an owner-approved set. The decisions below cover the remaining
technical choices. Sources were checked on 2026-12-14 (Pixabay API docs and
licence summary, Openverse API and docs).

## R1 — Image repository: Pixabay

- **Decision**: build the pool from the **Pixabay API**. Use `safesearch=true`
  ("only images suitable for all ages"), `image_type=photo` or `illustration`,
  and `min_width` 600. Download the `webformatURL` rendition (at most 640 px
  wide).
- **Rationale**:
  - **Licence**: the Pixabay Content License needs no attribution ("Use Content
    without having to attribute the author"). That meets FR-002 with no credit
    line in the mail.
  - **Safety**: the all-ages filter is documented, and Pixabay moderates its
    content. That is the "sane and safe" part of the request.
  - **Size**: the 640 px rendition is the right size for email (FR-006). No
    image-processing library is needed.
  - **Limits**: about 100 requests per 60 s per key. A curation run needs about
    5–10 requests a few times a year.
- **Cost**: a free API key. It goes in `.secret.json` as the optional key
  `PIXABAY_API_KEY` (Principle II), and only the curation tool needs it.
  Sending never does.
- **Terms that shape the design**:
  - *"permanent hotlinking … is not allowed … download them to your server
    first"*: the images are downloaded and the mail embeds its own copy. The
    mail already works this way (inline CID image).
  - *"show your users where the images … are from, whenever search results are
    displayed"*: the review page links every candidate to its Pixabay page.
  - *"requests must be cached for 24 hours"* and *"Systematic mass downloads
    are not allowed"*: curation is manual, small and infrequent.
  - The licence forbids distributing content "on a Standalone basis". So the
    approved image files are **not committed** (see R2).
  - The licence forbids immoral use, "especially Content which features
    recognisable people". This matches FR-002 (no identifiable people), which
    is pre-filtered by tags (R4) and then checked by the owner.
- **Alternatives considered**:
  - **Openverse**: no key needed, and its CC0 images could be committed. But
    its filter parameter names, its mature-content default and its anonymous
    limits couldn't be confirmed from the docs. Its CC0 results are also mixed:
    many are SVG diagrams or maps from Wikimedia, so each candidate needs more
    filtering and review work.
  - **Wikimedia Commons** directly: licences vary per file and there's no simple
    all-ages filter.
  - **Unsplash and Pexels**: both need a key, and their API guidelines require
    showing attribution. That conflicts with "no credit line".
- **To check during implementation**: the Pixabay `id` request parameter, which
  looks up a single image (used by `sync`, R2). If it's missing, `sync` falls
  back to re-running the stored query and matching IDs.

## R2 — What is committed and what is synced

- **Decision**:
  - **Committed**: `images/catalog.json`. It holds every reviewed candidate:
    Pixabay ID, page URL, tags, licence, review date and status. There's no
    personal data in it.
  - **Not committed** (gitignored): `images/pool/` (the approved image files)
    and `images/candidates/` (the review area).
  - A `sync` command in the curation tool downloads any approved image that's
    missing locally. It looks each one up again by ID with the owner's key, so
    the server or a fresh clone gets the pool with one command after
    `git pull`.
- **Rationale**: this respects the licence's ban on standalone redistribution
  (the repository could become public; Constitution II). The catalog stays the
  single, versioned record of the owner's decisions, so approvals and
  rejections survive a re-clone (FR-001a "never offered again", FR-003).
- **Alternatives considered**:
  - Committing the images (rejected: licence risk).
  - Copying `images/pool/` to the server by hand, like the secrets (rejected
    as the main path: easy to forget after a top-up). It still works as a
    manual fallback.

## R3 — The review workflow (FR-001a, FR-004)

- **Decision**: one small command-line tool, `curate_images.py`, with three
  subcommands:
  1. `fetch`: queries Pixabay with a fixed list of birthday search terms and
     downloads new candidates to `images/candidates/`. It skips any ID already
     in the catalog, whatever its status. It also writes a local
     `images/candidates/review.html` contact sheet showing each picture, its
     tags, a link to its Pixabay page and the licence.
  2. `approve`: the owner first **deletes the rejected files** (Finder or Quick
     Look), then runs this. Candidates still present move to `images/pool/` as
     `approved`. Candidates that were fetched but deleted become `rejected`.
  3. `exclude <id>`: an approved image later found unsuitable becomes
     `excluded`, and its file is deleted.

  `sync` (R2) is a fourth subcommand.
- **Rationale**: reviewing images is visual, and the owner reviews on a Mac.
  Deleting files in Finder or Quick Look is the most natural way to say "no".
  It needs no web server and no UI code (Principle I). The HTML contact sheet
  is read-only and only provides source and licence context.
- **Alternatives considered**:
  - A local web app with approve/reject buttons (rejected: a server and state
    handling just for a once-a-year task).
  - Answering "y/n" per image in the terminal (rejected: no visual preview).

## R4 — Automatic pre-filters before review (FR-001a, FR-002, FR-006)

- **Decision**: drop a candidate before download or review if any of these
  apply:
  - its tags contain a person word (`people, person, woman, man, girl, boy,
    child, kid, baby, family, couple, portrait`)
  - its file is over 500 KB
  - it isn't JPEG or PNG
  - its ID is already in the catalog
- **Rationale**: this keeps the owner's review focused. The owner still has
  the final say (FR-002 holds with or without the filter). Logos and text in
  the image can't be detected reliably from metadata, so they're left to the
  owner's review.

## R5 — Image choice at send time (FR-001, FR-005)

- **Decision**: the candidate images are the `approved` catalog entries whose
  file exists in `images/pool/`. If there are none, the candidates are the
  bundled `content.IMAGE_PATHS` (from spec 004), and the fallback is logged.
  The send path never makes a network call.
- **Image identity**: a catalog image is identified as `pixabay:<id>`; a bundled
  image by its file name. These identities are what the history stores (R7).

## R6 — Texts: discovery, milestones, drafts (FR-011, FR-012, FR-013)

- **Decision**:
  - **Regular texts**: every `letter_templates/letter_*.txt`, found by sorted
    file listing. This replaces spec 004's fixed `TEMPLATE_PATHS` tuple, on
    purpose: spec 004 deferred discovery only because it changes the rotation,
    and here changing the rotation is the goal.
  - **Milestone texts**: `letter_templates/milestone_*.txt`. They use one new
    placeholder, `[AGE]`, on top of `[TITLE]`, `[NAME]` and `[SENDER]`.
  - **When**: a milestone text is used when the age turning today is 18, 30,
    40, 50, 60, 70, 80, 90 or 100.
  - **New texts**: about 8 regular and 3 milestone texts are drafted in German
    with Swiss spelling ("ss", no "ß"), in varied tones (warm, funny, short,
    poetic). The owner reviews them in a test-mode mail before merging. A
    text is approved when it's merged into `main`.
- **Rationale**: dropping a text file in is all it takes to add one. Milestone
  texts are separate files because they need `[AGE]` and a different pool.
- **Image discovery**: the bundled fallback images stay as an explicit tuple.
  The catalog is now the list of pool images.

## R7 — Greeting history: format, location, test isolation (FR-007 to FR-010)

- **Decision**:
  - **Files**: `.greeting_history.json` in the repo root for real runs, and
    `.greeting_history.test.json` for `--test` runs. Both are gitignored.
  - **Content**: a JSON object keyed by lower-cased email address. Each value
    is a list of the last 3 greetings: `date`, `image`, `text`, `extra`.
  - **When saved**: after each *successful* send, written to a temporary file
    and then renamed over the old one.
  - **Missing or unreadable file**: treated as empty history, with a warning in
    the log. It never stops a run (Principle IV).
- **Rationale**: the recipient list is already identified by email address (spec
  assumption). Keeping test runs in a separate file meets FR-009 while still
  letting a series of test runs show the no-repeat behaviour. Saving after each
  send means a crash halfway through doesn't lose earlier choices. Three entries
  per person keep the file small (FR-007).
- **Alternatives considered**: SQLite (rejected: heavier than needed for a few
  dozen people, Principle I); storing history in the CSV (rejected: the app
  would then edit a file the owner maintains by hand).

## R8 — Choosing with history (FR-008)

- **Decision**: one helper, `pick(options, recent)`, does this:
  1. Prefer options **not** in `recent`, chosen at random.
  2. If every option is in `recent`, pick the option whose last use is
     **oldest**.

  The same helper is used for image, text and extra kind.
- **Rationale**: one small, easy-to-test rule meets FR-008, including the
  pool-too-small case.

## R9 — Fun facts (FR-014, FR-015)

- **Decision**: three kinds of fact, each based only on the birth date and
  today:
  - `fact:days`: "Heute bist du 12'345 Tage alt."
  - `fact:weekday`: "Du bist an einem Sonntag zur Welt gekommen."
  - `fact:next_round`: "Am 03.05.2027 feierst du deinen 13'000. Tag!" (the next
    multiple of 1000 days from today)

  **Formatting**:
  - Numbers use an apostrophe as the thousands separator, so
    `f"{n:,}".replace(",", "'")` gives 12'345.
  - Weekday names come from a fixed German list, never from the system locale,
    so the server's locale can't change them.
  - Dates are written `dd.mm.yyyy`.
- **Extra kinds**: there are four. Chart songs are offered only to people born
  in 1958 or later. `pick` with the person's history decides the kind. If
  chart songs are picked but the lookup fails, a fact kind is used instead.
- **Unusable birth date**: a birth date that isn't a real date, or lies in the
  future, leaves out the extra and the milestone (spec edge case).
- **Rationale**: no network and no failure mode, so it can be fully tested
  offline with fixed dates.

## R10 — Integration and the invariants from spec 004

- **Decision**:
  - `main.send_to_person` gets the person's recent history and returns what it
    chose: `Choice(image, text, extra)`.
  - `run()` loads the history at the start (the real or test file), saves it
    after each successful send, and logs the choice (FR-018).
- **Unchanged**: routing, exit codes and the MIME structure. The spec-004 tests
  pin them down. Only their fake `send_to_person` needs the new parameter and
  return value. The inline image can now be a JPEG, which `mailer` already
  supports since spec 004 (R5).
- **Constitution**: Technology & Data Constraints doesn't list an image
  repository. Pixabay is an *addition* used only by the owner-run curation tool;
  sending isn't affected. It's justified under Principle I in plan.md. After
  merging, a PATCH amendment adds it to the constraints.
