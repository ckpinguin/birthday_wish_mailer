# Birthday Reminder

Since I'm so bad at remembering b'days and my proton calendar does not yet support a useful API and does not even show b'days on calendar, I had to find my own solution.

## Requirements

- Python 3.12 or newer
- The following files in the repo root — they are **gitignored on purpose**
  (secrets / personal data), so copy them to the server manually:
  - `.secret.json` with the keys `SENDER`, `LOGIN`, `PASSWORD`, `FROM_ADDR`,
    `PORT`, `MAILHOST`, `OWNER_RECIPIENT` (your own address — all real
    birthday mail goes there for review, see below) and optionally
    `BCC_ADDR`, `TEST_RECIPIENT` (test mails go there; falls back to
    `BCC_ADDR`). No Spotify credentials or developer account are needed —
    song links point to Spotify search results, built without any API call.
    Optional `PIXABAY_API_KEY` is only used by the image curation tool (see
    "Image pool").
  - `birthdays.csv` and `TEST_birthdays.csv` with the columns
    `firstname,gender,email,year,month,day,active`

### Dependencies

Only two runtime libraries (everything else is standard library):

- `requests` — HTTP client for the Billboard chart page; de-facto standard,
  clearer than stdlib `urllib`
- `beautifulsoup4` — robust CSS-selector parsing of the Billboard chart page;
  hand-rolled HTML parsing would be brittle and unreadable

Dev-only tools live in `requirements-dev.txt` (`pytest`, `flake8`):

```sh
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest      # offline test suite (no mails, no network)
.venv/bin/python -m flake8 .    # style check
```

## Running it

`run.sh` creates the venv on first use (installing `requirements.txt`) and then
runs the app through it, so this is all you need:

```sh
./run.sh --test   # sends to the test recipient from .secret.json — always try this first
./run.sh          # the real thing
```

If your default `python3` is too new, point the bootstrap at another
interpreter once: `PYTHON=python3.12 ./run.sh --test`

## Review-and-forward workflow

The app never mails a birthday person directly. Every generated greeting is
delivered to `OWNER_RECIPIENT` (e.g. `you@example.com`) so you can add a
personal touch first:

1. On a birthday, you receive one mail per person, subject
   `Geburtstagsmail für <name> (<address>)`.
2. The mail starts with a grey dashed box naming the intended recipient;
   below it sits the finished greeting exactly as they should see it.
3. Forward the mail: delete the grey box, add your personal line, set a
   normal subject, and send it to the address from the box.

A real run without `OWNER_RECIPIENT` in `.secret.json` stops with an error
before sending anything (exit code 1). Test runs (`--test`) still deliver to
`TEST_RECIPIENT`, using the same review layout.

## Image pool

Greetings pick their picture from a pool of birthday images that you approve
once, image by image. The candidates come from [Pixabay](https://pixabay.com)
(all-ages filter on, licence needs no credit line). Sending never contacts
Pixabay; if the pool is empty, the three bundled images are used.

One-time setup: create a free Pixabay account, open
<https://pixabay.com/api/docs/> while logged in, copy the key shown in the
`key` row of "Search Images", and add it to `.secret.json` as
`"PIXABAY_API_KEY": "<key>"`. Only the curation tool below needs it.

Top up the pool (e.g. once a year), on the Mac:

```sh
.venv/bin/python curate_images.py fetch      # downloads candidates
open images/candidates/review.html           # sources and licences
open images/candidates                       # delete the ones you don't want
.venv/bin/python curate_images.py approve    # the rest joins the pool
git add images/catalog.json && git commit -m "image pool update"
```

Rejected images are never offered again. To retire an approved image later:
`.venv/bin/python curate_images.py exclude <id>` (the id is in the log line of
the greeting that used it).

The image files themselves are **not committed** — Pixabay's licence forbids
redistributing them on their own. `images/catalog.json` (committed) records
every decision, so on the server (or a fresh clone) one command restores the
pool after `git pull`, provided the key is in the server's `.secret.json`:

```sh
.venv/bin/python curate_images.py sync
```

Without the key on the server, copy the folder instead:
`rsync -a images/pool/ <server>:/home/chrigi/birthday_wish_mailer/images/pool/`

## Texts, extras and variety

- **Texts**: every `letter_templates/letter_*.txt` is a regular greeting;
  drop in a new file to add one. On round birthdays (18, 30, 40, … 100) a
  `letter_templates/milestone_*.txt` text is used instead; these may use
  `[AGE]` besides `[TITLE]`, `[NAME]` and `[SENDER]`.
- **P.S.**: either the top-3 US chart songs on the birth date (born 1958 or
  later) or a fun fact ("Heute bist du 12'345 Tage alt", weekday of birth,
  next 1000-day mark). If the chart lookup fails, a fun fact is used.
- **No repeats**: `.greeting_history.json` remembers the image, text and P.S.
  kind of each person's last 3 greetings, so nobody gets the same again.
  Test runs use `.greeting_history.test.json` instead. Both files contain
  addresses and stay out of git; delete one to start fresh.

## Daily run on the homeserver (systemd timer)

A systemd timer is used instead of a cronjob because `Persistent=true` catches
up on missed runs after downtime (cron would silently skip the birthday), and
logs land in journald.

```sh
sudo cp deploy/birthday-mailer.service deploy/birthday-mailer.timer /etc/systemd/system/
sudo nano /etc/systemd/system/birthday-mailer.service   # only needed on another host, see below
sudo systemctl daemon-reload
sudo systemctl enable --now birthday-mailer.timer
```

The committed service runs the app from `/home/chrigi/birthday_wish_mailer`
as user `chris` — the homeserver's actual setup. On another host, adjust
`User=`, `WorkingDirectory=` and `ExecStart=` to match.

Check that it's scheduled and see the logs of past runs:

```sh
systemctl list-timers birthday-mailer.timer
journalctl -u birthday-mailer.service
```

The timer fires daily at 08:30 (edit `OnCalendar=` in the timer to taste).
To trigger a real run immediately: `sudo systemctl start birthday-mailer.service`
— but run `./run.sh --test` first after any change to templates or mail code.

### Cron alternative

If you prefer plain cron, this line does the same minus the catch-up behavior:

```text
30 8 * * * /home/chrigi/birthday_wish_mailer/run.sh >> /home/chrigi/birthday_wish_mailer/mailer.log 2>&1
```
