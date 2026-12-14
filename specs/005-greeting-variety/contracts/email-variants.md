# Contract: Greeting Variants and Log Lines

**Feature**: [../spec.md](../spec.md) | Requirements: FR-012 to FR-018

Unchanged from spec 002 and spec 004: subject, routing box, recipients, the
MIME structure (the image subtype may now be `jpeg`) and exit codes.

## Body order (unchanged)

```text
routing box → greeting text → P.S. extra (if any) → inline image
```

## P.S. variants (German; HTML-escaped like today)

| Kind | Rendered text |
| --- | --- |
| `charts` | unchanged: `P.S. Die 3 Top-Songs der US-Charts am {d.m.yyyy} waren:` + hint + list with Spotify links |
| `fact:days` | `P.S. Wusstest du? Heute bist du {N} Tage alt.` |
| `fact:weekday` | `P.S. Wusstest du? Du bist an einem {Wochentag} zur Welt gekommen.` |
| `fact:next_round` | `P.S. Wusstest du? Am {dd.mm.yyyy} feierst du deinen {N}. Tag!` |

- `{N}` uses an apostrophe as the thousands separator: `12'345`. Below 1000,
  there's no separator.
- `{Wochentag}` is one of `Montag, Dienstag, Mittwoch, Donnerstag, Freitag,
  Samstag, Sonntag`.
- `fact:next_round` is the next multiple of 1000 days **after** today. If today
  *is* a multiple, that's the next one, 1000 days later.
- Every fact is wrapped in `<p>…</p>`, the same as the chart P.S. intro.

**Example** (born 05.03.1990, today 14.12.2026): `fact:days` is
`P.S. Wusstest du? Heute bist du 13'433 Tage alt.` This fixed example is used
as a test vector.

## Milestone texts

They have the same structure as the regular texts, plus `[AGE]`, e.g.
`Zum [AGE]. Geburtstag …`. The salutation (`Liebe`/`Lieber`), the name and the
sender behave as before.

## Log lines (FR-018, Principle V)

These come in addition to the existing lines:

```text
INFO greeting for <firstname>: text=<file> image=<id> extra=<kind|none>
INFO image pool: <n> approved image(s) available
WARNING image pool empty - using bundled images
WARNING greeting history unreadable (<reason>) - starting empty
INFO charts unavailable - using <fact kind> instead
```

For a pool image, the log line includes its `page_url` after the id, so each
image's source can be traced from the log alone.
