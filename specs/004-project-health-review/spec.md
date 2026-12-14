# Feature Specification: Project Health Review

**Feature Branch**: `004-project-health-review`

**Created**: 2026-12-14

**Status**: Draft

**Input**: User description: "Take a look at the project and make suggestions for improvement without changing the functionality yet."

## Review Findings *(context for this spec)*

A review of the project as of commit `09950bd` turned up the findings below.
Everything in the user stories is **behavior-preserving**: what greetings
contain, who receives them and when stays exactly the same. Suggestions that
*would* change behavior are listed under
[Out of Scope — Candidates for Later Features](#out-of-scope--candidates-for-later-features).

| # | Area | Finding |
| --- | --- | --- |
| F1 | Deployment docs | The README says the timer fires at 08:00, but it fires at 08:30. Its cron example and setup steps use a generic `/home/<USER>` path instead of the real install location, `/home/chrigi/birthday_wish_mailer`. |
| F2 | Governance docs | The constitution still names Fly.io as the deployment target (Principle V, Technology & Data Constraints). It also still lists "Spotify API keys" as secrets and "requests against the Spotify Web API" as part of the core stack. Both have been out of date since the homeserver migration and spec 003. |
| F3 | Safety net | The most important rule (a real run sends greetings **only** to the owner and never to the birthday person, from spec 002) has no automated check. Neither do the run orchestration (exit codes 0/1/2, what happens when one send fails) or message assembly (inline image, Bcc). All 32 existing checks cover helper functions only. |
| F4 | Repo hygiene | Leftovers from retired hosting and integrations remain: `.dockerignore` (lists `fly.toml`), plus ignore rules for `*.toml`, `Procfile`, `.credentials.json`, `.cache` and `*.spec`. The `*.toml` rule would also silently ignore any future `pyproject.toml`. An untracked `.cache` file from February 2024 (probably an old Spotify token cache) is still in the working copy. |
| F5 | Repo hygiene | 8 of the 11 committed images are never used. Only `small_bday1–3.png` are picked; the 4 large/JPG images, the 3 small JPG copies and `small_bday4.png` are dead weight. |
| F6 | Tooling | Running the style check from the repo root reports 16 findings, all of them in spec-kit's own scripts under `.specify/`, not in app code. So "flake8-clean" can't be confirmed in one command. |
| F7 | Code clarity | The template and image counts are fixed numbers in code, so they don't follow the folders. Adding a letter template means editing code too. The image is always declared as PNG, whatever the file type. |

The committed systemd service (`/home/chrigi/birthday_wish_mailer`, run as
`chris`) matches the running homeserver and stays unchanged.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A safety net for the "never mail the birthday person" rule (Priority: P1)

As the owner, before I change anything in the run logic, I get automated offline
checks that fail loudly if a real run would ever address a mail to the birthday
person. The same checks catch a wrong exit code or one failed send stopping the
others. That way, the later improvements (and the out-of-scope candidates) can be
made without fear.

**Why this priority**: Emails can't be unsent (Constitution Principle III), and
the review-and-forward rule is the project's core safety promise. Right now
nothing but manual test runs protects it (F3). This safety net has to exist
before any behavior-changing work.

**Independent Test**: Temporarily break the routing on purpose (e.g. address the
birthday person) and confirm the checks fail. Then restore it and confirm they
pass, with no network access and no mail sent.

**Acceptance Scenarios**:

1. **Given** a real-mode run with two birthdays today, **When** the checks run,
   **Then** they confirm both mails go to the owner address and none goes to
   either birthday person.
2. **Given** a test-mode run, **When** the checks run, **Then** they confirm
   mails go to the test recipient, or to the Bcc address if no test recipient is
   set.
3. **Given** sending fails for the first of two people, **When** the checks run,
   **Then** they confirm the second mail is still attempted and the run ends with
   the "partial failure" exit code.
4. **Given** missing configuration or no birthdays today, **When** the checks run,
   **Then** they confirm the documented exit codes (1 and 0) and that no mail is
   attempted.
5. **Given** a composed greeting, **When** the checks run, **Then** they confirm
   the message carries the HTML body, the embedded image referenced by the body,
   and the Bcc header only when one is configured.

---

### User Story 2 - Docs and principles describe the project as it is (Priority: P2)

As the owner (or a future me after a long break), I can trust the README and the
constitution: run time, install location, hosting platform, integrations and
secrets all match reality.

**Why this priority**: Wrong docs cost time and lead to wrong decisions (F1, F2),
e.g. a plan judged against Fly.io constraints. But they can't cause a missed
birthday on their own.

**Independent Test**: Read the README and constitution side by side with the unit
files, the configuration keys and the code, and list every contradiction. The
target is zero.

**Acceptance Scenarios**:

1. **Given** the README, **When** I look up when the mailer runs, **Then** it
   states the same time as the timer.
2. **Given** the README deployment section, **When** I compare it with the
   committed service definition, **Then** the install location and run-as
   account match, and so do the paths in the cron alternative.
3. **Given** the constitution, **When** a plan runs its Constitution Check,
   **Then** no principle or constraint refers to Fly.io, Spotify API keys or the
   Spotify Web API, and the amendment follows the constitution's own versioning
   rule.

---

### User Story 3 - A tidy repository with a one-command quality check (Priority: P3)

As the owner, the repository contains only what the mailer, its docs and its
checks need, and a single style-check command over the project reports zero
findings.

**Why this priority**: These are cleanups (F4–F7). Nice to have, low risk, and
they make every future change a little easier.

**Independent Test**: List every tracked file and confirm each one is used by
the app, the docs, the tests or the tooling. Run the style check from the repo
root and get zero findings. Do one test-mode run and get the same greeting
structure as before.

**Acceptance Scenarios**:

1. **Given** the ignore rules, **When** I read them, **Then** each one protects a
   file that the current setup can actually produce (secrets, recipient data,
   tool caches, the local environment), and none would hide a legitimate
   project configuration file.
2. **Given** the image folder, **When** I compare it with what the app picks,
   **Then** it holds no unused images.
3. **Given** the style check run from the repo root, **When** it finishes,
   **Then** it reports zero findings and does not judge third-party tooling.
4. **Given** the template and image selection, **When** someone reads it,
   **Then** it's obvious which files can be picked, with exactly the same set of
   candidates as today.

---

### Edge Cases

- **Stale token on disk**: the old `.cache` file may still hold a valid Spotify
  token. Deleting it locally doesn't revoke it on Spotify's side.
- **Cleanup touching runtime files**: removing an image or ignore rule that the
  app or the server setup still uses would be a behavior change. Every removal
  has to be confirmed against what the app actually picks or reads.
- **Image type**: changing the image's declared type (F7) must keep exactly the
  same bytes and type for today's PNG images. Only the code that derives the
  type changes.
- **Leftover documentation**: older specs (001–003) mention Fly.io and the
  Spotify Web API as history. They are records, not current docs, and stay
  unchanged.

## Requirements *(mandatory)*

### Functional Requirements

#### Behavior preservation (applies to everything below)

- **FR-000**: No change in this feature may alter the content, recipients,
  subject, timing or exit codes of any run, or the committed deployment
  definition. A test-mode run before and after the feature must produce
  greetings with the same structure and the same routing.

#### Safety net (US1)

- **FR-001**: Automated offline checks MUST verify that in real mode every mail is
  addressed only to the owner, never to a birthday person, for one person and
  for several people.
- **FR-002**: Automated checks MUST verify test-mode routing, including the
  fallback from test recipient to Bcc address.
- **FR-003**: Automated checks MUST verify the documented exit codes (0 ok /
  nothing due, 1 startup problem, 2 partial send failure) and that one failed
  send doesn't stop the remaining sends.
- **FR-004**: Automated checks MUST verify message assembly: HTML body, an inline
  image that the body references, and Bcc only when configured.
- **FR-005**: All checks MUST run without network access and without sending mail.

#### Documentation (US2)

- **FR-006**: The README MUST state the timer's actual schedule (08:30) and the
  real install location and run-as account from the committed service
  definition, and MUST describe the cron alternative with paths consistent with
  that location.
- **FR-007**: The constitution MUST drop the out-of-date references to Fly.io,
  Spotify API keys and the Spotify Web API, describe the homeserver/systemd
  deployment, and record the amendment with a version bump and Sync Impact
  Report.

#### Hygiene (US3)

- **FR-008**: Unused images MUST be removed from the repository.
  `small_bday4.png` counts as unused because it isn't in the rotation today.
- **FR-009**: Ignore rules and ignore files left over from retired hosting and
  integrations (Fly.io, Procfile-based hosting, Spotify OAuth caches, packaging
  specs) MUST be removed or narrowed, so they don't hide legitimate project
  files.
- **FR-010**: The owner MUST be told to delete the stale local `.cache` token
  file and revoke the old Spotify app credentials. This is a manual step outside
  the repository.
- **FR-011**: A single style-check command from the repo root MUST report zero
  findings, with third-party tooling folders excluded.
- **FR-012**: Template and image selection MUST make the set of candidates
  explicit and keep it exactly as it is today (three templates, three PNG
  images). The inline image's declared type MUST come from the file itself and
  not be hard-coded.

### Key Entities

- **Routing rule**: real mode → owner address only; test mode → test recipient,
  else Bcc address. Never the birthday person's address.
- **Deployment definition**: the scheduled service and timer committed to the
  repo. Attributes: run-as account, install location, schedule, catch-up
  behavior. This is the source of truth the README is checked against.
- **Project principles (constitution)**: the rules every plan is checked against.
  Versioned, with an amendment history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Breaking the routing rule on purpose makes the automated checks
  fail **100%** of the time. The full check suite runs offline in under 10
  seconds.
- **SC-002**: A review pass finds **0** contradictions between the README, the
  constitution and the actual setup (schedule, paths, hosting, integrations,
  secrets).
- **SC-003**: A test-mode run before and after the feature shows **0**
  differences in routing, subject, structure, image and postscript, apart from
  the expected random choice of template and image.
- **SC-004**: The single style-check command over the repository reports **0**
  findings.
- **SC-005**: **100%** of tracked files are used by the app, the docs, the checks
  or the tooling.

## Assumptions

- The homeserver runs the mailer from `/home/chrigi/birthday_wish_mailer` as the
  committed service file says (confirmed by the owner on 2026-12-14). The
  deployment definition is correct and isn't changed.
- Unused images are removed rather than archived. Git history keeps them if
  they're ever needed again.
- Specs 001–003 are historical records and are not rewritten.
- `.specify/` and `.claude/` are third-party tooling and are excluded from the
  style check, not reformatted.
- The work happens on a feature branch and gets a test-mode run before merging
  (Constitution Principles III and Development Workflow).

## Out of Scope — Candidates for Later Features

These change behavior, so they're only recorded here. They're ordered by risk of
a missed or wrong greeting. Each one could become its own `/speckit-specify` run
once the safety net from US1 is in place.

1. **A hung run blocks every following day**: the mail server connection has no
   timeout, and the one-shot service has no run-time limit. If a send hangs,
   the service never finishes, so the timer won't start the next daily run. All
   following birthdays are then missed silently.
2. **Nobody hears about failed runs**: exit codes 1 and 2 only end up in the
   system log. An owner notification on failure (for example a failure hook on
   the service) would make Principle V actionable.
3. **29 February birthdays**: people born on 29 February never get a greeting in
   non-leap years. Decide on 28 Feb or 1 Mar.
4. **Bad recipient rows are skipped silently**: impossible dates (e.g. 31.2.),
   duplicate rows and gender values other than `f`/`m` (which quietly become
   "Lieber") aren't reported. A data check at load time would catch typos before
   a birthday is missed.
5. **Dependency updates aren't picked up**: the run script only installs
   dependencies when it creates the environment, so changes to the dependency
   list after a `git pull` are never installed.
6. **Deliverability**: the greeting is HTML-only. Adding a plain-text part and an
   identifying user agent for the chart lookup would cut spam-filter and
   blocking risk.
7. **Template and image discovery**: picking candidates from whatever is in the
   folders (instead of a fixed list) would let new templates/images go live
   without a code change. Because this changes the rotation, it's deferred.
8. **Service hardening**: standard systemd sandboxing options. They need to be
   checked against the SELinux setup on the server, so they're deferred.
