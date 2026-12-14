# Feature Specification: Greeting Variety

**Feature Branch**: `005-greeting-variety`

**Created**: 2026-12-14

**Status**: Draft

**Input**: User description: "OK now you can come up with more ideas on how to make it more diverse. You could for example take images from a sane and safe image repository."

## Starting Point

Today every greeting is built from a very small pool:

- **3 texts**. Two of them are almost the same ("Happy birthday! … Cheers!").
- **3 images**.
- **One kind of extra**: the "top 3 US chart songs on your birth date"
  postscript. People born before 1958 get no extra at all.

Someone on the list for a few years will soon recognise the same mail. The
owner reviews every greeting before forwarding it (spec 002), so the owner sees
the repetition too.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A fresh, safe birthday image from a trusted free collection (Priority: P1)

As the owner, the greeting I receive for review shows a cheerful,
birthday-themed image from a pool that I approved once, image by image. The
candidates come from a large, reputable collection of free images. The image
is suitable for all ages, I'm allowed to forward it, and it's rarely one I've
seen before.

Building the pool is a separate step that I start when I want to add images
(e.g. once a year). It gathers candidates from the collection and shows them
to me, and only the images I approve join the pool. Sending a greeting never
contacts the collection.

**Why this priority**: The user asked for this explicitly, and it's the most
visible part of the mail. Going from 3 images to dozens is the single biggest
variety gain.

**Independent Test**: Run the pool-building step, approve some candidates and
reject others. Then generate 30 test greetings with the network switched off,
count the distinct images, and confirm that every image shown was approved.

**Acceptance Scenarios**:

1. **Given** an approved pool, **When** a greeting is generated, **Then** it
   shows an image from that pool, without any network access.
2. **Given** the pool-building step has gathered candidates, **When** the owner
   reviews them, **Then** each candidate shows its preview, source page and
   licence. Only approved candidates join the pool, and rejected ones are never
   offered again.
3. **Given** the approved pool is empty, missing or its image files are
   unreadable, **When** a greeting is generated, **Then** it still goes out
   with one of the bundled images, and the log notes the fallback.
4. **Given** any image in the pool, **When** the owner checks its origin,
   **Then** its source page and licence can be looked up, and the licence
   allows reuse in a private email without an attribution line.

---

### User Story 2 - No déjà vu: the same person doesn't get the same mail twice in a row (Priority: P2)

As the owner, when I forward a greeting to someone, I can trust that they
didn't get the same image or the same text in the past few years.

**Why this priority**: A bigger pool alone still allows repeats by chance.
Remembering what each person got turns "probably different" into "definitely
different". That's what the recipient notices.

**Independent Test**: Simulate three consecutive years of birthdays for the
same person and check that no image and no text repeats.

**Acceptance Scenarios**:

1. **Given** a person received image X and text Y last year, **When** this
   year's greeting is generated, **Then** it uses neither X nor Y.
2. **Given** a person has no history yet, **When** their greeting is generated,
   **Then** any image and text from the pool can be chosen.
3. **Given** the pool is too small to avoid every recent repeat, **When** a
   greeting is generated, **Then** the least recently used option is chosen,
   and the greeting is still sent.
4. **Given** a test-mode run, **When** greetings are generated, **Then** the
   real recipients' history is neither read for the choice nor changed.

---

### User Story 3 - More texts, and special words for milestone birthdays (Priority: P3)

As the owner, I can choose from a broader set of German greeting texts in
different tones (warm, funny, short, poetic). On milestone birthdays (18 and
every round decade: 30, 40, 50, …) the greeting acknowledges the occasion.

**Why this priority**: The text is what the recipient reads first. More tones
make the greetings feel less like form letters. Milestones are where a generic
text stands out most.

**Independent Test**: Generate greetings for a 34-year-old and a 40-year-old
and check that only the second gets a milestone text naming the age. Count the
regular texts in the pool.

**Acceptance Scenarios**:

1. **Given** a person turns 40 today, **When** their greeting is generated,
   **Then** it uses a milestone text that mentions turning 40.
2. **Given** a person turns 34 today, **When** their greeting is generated,
   **Then** it uses a regular text from a pool of at least 10.
3. **Given** any text, **When** it's filled in, **Then** salutation, name and
   sender are correct for the person's gender, as they are today.

---

### User Story 4 - An "on your birthday" extra for everyone (Priority: P4)

As the owner, every greeting carries a small personal extra, including for
people born before 1958, who get none today. The kind of extra varies from
year to year: the chart songs, or a fun fact about their life so far ("Today
you're 12'345 days old", "You were born on a Sunday").

**Why this priority**: It closes a real gap for older recipients and adds
variety cheaply. The fun facts come from the birth date alone, so no outside
source can fail.

**Independent Test**: Generate greetings for someone born in 1950 and someone
born in 1990, and check that both carry an extra.

**Acceptance Scenarios**:

1. **Given** a person born before 1958, **When** their greeting is generated,
   **Then** it contains a fun-fact extra based on their birth date.
2. **Given** a person born in 1958 or later, **When** their greeting is
   generated, **Then** it contains either the chart songs or a fun fact, and
   the kind of extra varies from year to year for the same person (US2 history).
3. **Given** the chart lookup fails, **When** the greeting is generated,
   **Then** a fun-fact extra is used instead of no extra (Principle IV).

---

### Edge Cases

- **Unsuitable image**: if an image turns out to be off-topic, low quality or
  inappropriate, the owner can exclude it permanently, and it's never chosen
  again.
- **Huge images**: images above a reasonable size are scaled down or skipped,
  so the mail stays easy to forward and quick to load.
- **Licence changes**: an image's licence is recorded at the time it joins the
  pool. Later changes at the source don't affect images already approved.
- **History contains personal data**: the per-person history links names or
  addresses to dates, so it's treated like the recipient list and never
  committed.
- **Birthday on 29 February**: unchanged from today (still out of scope, see
  spec 004 candidates). Fun facts still work on the dates when a greeting does
  go out.
- **Two people with the same birthday**: each gets an independent choice. They
  may get the same image on the same day; that's acceptable because they're
  different recipients.
- **Age unknown or implausible** (e.g. birth year in the future): no milestone
  text and no age-based fun fact. A regular greeting goes out.

## Requirements *(mandatory)*

### Functional Requirements

#### Images (US1)

- **FR-001**: Greetings MUST draw their image from an owner-approved pool of
  at least 30 birthday-themed images, which come from a reputable free-image
  repository. The bundled images stay as a fallback. Sending a greeting MUST
  NOT contact the repository.
- **FR-001a**: A separate pool-building step, started by the owner, MUST
  gather candidates from the repository and present each one for approval
  (preview, source page, licence). Only approved candidates join the pool,
  rejected candidates MUST NOT be offered again, and candidates that break
  FR-002's licence or size rules MUST be filtered out before review.
- **FR-002**: Every image in the pool MUST:
  - be birthday-themed (cake, balloons, candles, confetti, flowers, gifts)
  - be suitable for all ages
  - contain no identifiable people, no brands or logos, and no lettering
    other than a neutral birthday wish
  - carry a licence that allows reuse in private email without attribution
- **FR-003**: For each pool image, the system MUST record its source page and
  licence, so its origin can be checked later.
- **FR-004**: The owner MUST be able to exclude any image permanently.
- **FR-005**: If the approved pool is empty, missing or has no readable image
  left after exclusions, the greeting MUST still be sent with a bundled image,
  and the fallback MUST be logged (Principles IV, V).
- **FR-006**: Images in greetings MUST stay small enough for comfortable email
  use: no more than 500 KB each, and no wider than mail clients display
  sensibly.

#### No repeats (US2)

- **FR-007**: The system MUST remember, per recipient, which image, text and
  kind of extra they got in their last 3 greetings.
- **FR-008**: The choice MUST avoid anything in that recipient's remembered
  history. If that's impossible, it MUST fall back to the least recently used
  option, and never skip the greeting.
- **FR-009**: Test-mode runs MUST NOT read or change the real recipients'
  history.
- **FR-010**: The history MUST be stored outside version control, like the
  recipient list (Principle II).

#### Texts (US3)

- **FR-011**: The pool MUST contain at least 10 regular German greeting texts
  in clearly different tones. The owner approves each new text before it joins
  the pool.
- **FR-012**: On milestone birthdays (18, and every round decade from 30
  upward), the greeting MUST use a milestone text that names the age.
- **FR-013**: All texts MUST keep today's personalisation: gender-appropriate
  salutation, first name and sender.

#### Extras (US4)

- **FR-014**: Every greeting MUST include an "on your birthday" extra, unless
  the birth date is unusable.
- **FR-015**: Fun-fact extras MUST be based only on the birth date and today's
  date (for example days lived, weekday of birth, upcoming round "day
  birthday" such as 15'000 days). They MUST be in German, use Swiss number
  formatting (e.g. 12'345), and be correct.
- **FR-016**: For people born in 1958 or later, the kind of extra (chart songs
  or fun fact) MUST vary across years using the US2 history. If the chart
  lookup fails, a fun fact MUST be used instead.

#### Cross-cutting

- **FR-017**: Review routing (spec 002), test mode and the exit codes
  (spec 004 contracts) MUST stay unchanged. Every greeting still goes only to
  the owner or test recipient.
- **FR-018**: Each run's log MUST say which image (with its source), which text
  and which extra each greeting used.

### Key Entities

- **Image pool entry**: a birthday image from the repository. Attributes:
  file, source page, licence, date reviewed, status (candidate, approved,
  rejected, or excluded later). Only approved entries are used for greetings.
- **Greeting text**: a German text with placeholders. Attributes: tone, kind
  (regular or milestone), age if it's a milestone text, approved (yes/no).
- **Extra kind**: chart songs or one of the fun-fact types.
- **Greeting history entry**: per recipient and greeting: date, image used,
  text used, extra kind used. Last 3 kept. Personal data, never committed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across 30 generated greetings, at least 20 different images
  appear (today: at most 3).
- **SC-002**: In a manual review of the whole image pool, **100%** of images
  meet the safety rules (FR-002), and each origin can be traced in under a
  minute.
- **SC-003**: Across 3 simulated consecutive years for 10 recipients, **0** cases
  where a recipient gets the same image or text in consecutive greetings.
- **SC-004**: The text pool holds at least 10 regular texts (today: 3, with two
  near-duplicates). **100%** of milestone birthdays get a milestone text.
- **SC-005**: **100%** of greetings carry an "on your birthday" extra,
  including for people born before 1958 (today: 0% for them).
- **SC-006**: With no network access during sending, **100%** of greetings get
  an approved pool image. With the pool removed, **100%** are
  still sent with a bundled image.
- **SC-007**: No greeting mail exceeds 1 MB.

## Assumptions

- The owner still reviews every greeting before forwarding (spec 002). That's
  the final safety net for content, but the FR-002 rules must hold without it.
- **Decided 2026-12-14**: the pool is an approved set. The owner reviews
  candidates once per top-up; there's no live fetching at send time.
- "Reputable free-image repository" means a well-known collection of free
  images with explicit licences and its own content moderation, e.g.
  Wikimedia Commons, Openverse, Pixabay, Unsplash or Pexels. The plan picks the
  specific one.
- Only licences that need no attribution line are used (public domain, CC0 or
  equivalent free-use licences), so the greeting stays free of credit
  footnotes.
- New greeting texts are drafted as part of this feature (German, Swiss
  spelling with "ss" instead of "ß", as in the current texts), and the owner
  approves them before they go live.
- Milestones are 18, 30, 40, 50, 60, 70, 80, 90 and 100. The owner can still
  edit the age reference while reviewing before forwarding.
- History is kept for the last 3 greetings per recipient. A recipient is
  identified by their email address.

## Further Ideas (not in this feature)

Collected for later `/speckit-specify` runs. They're listed here so the variety
discussion is complete.

1. **Birthday twins**: famous people born on the same day, from a reputable
   encyclopaedia. Needs a content-safety filter (no controversial figures),
   so it's deferred.
2. **Local charts**: Swiss hit parade instead of (or as well as) the US charts.
   Fits the German-speaking recipients better, but depends on another site that
   is scraped.
3. **Seasonal touch**: an image or text matching the season or month (winter,
   summer, harvest), e.g. a snowy cake in January.
4. **Personal notes in the recipient list**: an optional column for a shared
   memory or hobby, prompting the owner when reviewing ("Remember: loves
   hiking").
5. **Language per person**: an optional column to send in English or French
   for non-German-speaking friends.
6. **Animated or video greeting**: deferred because of mail-client support and
   size.
