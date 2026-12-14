# Contract: Run Invariants (locked by the new checks)

**Feature**: [../spec.md](../spec.md) | Requirements: FR-000 to FR-005

These are existing, documented behaviors. This feature **doesn't change
them**. It adds offline checks that fail if any of them changes. Any later
feature that wants to change one has to update this contract and the matching
check on purpose.

## CLI surface (unchanged)

`python main.py [-t | --test]` (normally run via `./run.sh [--test]`). There
are no new flags.

## Exit codes

| Situation | Exit | Sends attempted |
| --- | --- | --- |
| `.secret.json` missing / invalid JSON / required key missing | 1 | 0 |
| Recipient CSV missing or unreadable | 1 | 0 |
| Real mode, `OWNER_RECIPIENT` not set | 1 | 0 |
| Test mode, neither `TEST_RECIPIENT` nor `BCC_ADDR` set | 1 | 0 |
| Nobody has a birthday today | 0 | 0 |
| All sends succeed | 0 | one per person due |
| At least one send fails | 2 | one per person due (a failure doesn't stop the rest) |

## Addressing

- Real mode: every message is addressed `To: <OWNER_RECIPIENT>`.
- Test mode: `To: <TEST_RECIPIENT>`, or `To: <BCC_ADDR>` if no test
  recipient is set.
- `Bcc: <BCC_ADDR>` is added to every message if configured, and left out
  otherwise.
- **The birthday person's address is never in `To`, `Cc` or `Bcc`.** It shows
  up only in the subject `Geburtstagsmail für <name> (<address>)` and in the
  routing box (spec 002 [review-email contract](../../002-owner-review-routing/contracts/review-email.md)).

## Message structure

```text
multipart/alternative
└── multipart/related
    ├── text/html          (body as composed by content.compose_html)
    └── image/png          (Content-ID: <birthday-image>, from the rotation)
```

The HTML part references the image as `cid:birthday-image`.

## Logging (Principle V, unchanged)

The checks don't assert log text. Log lines stay as they are: matched
recipients, chart outcome, and each send with its intended and actual address.
