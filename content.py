"""Choose templates/images and compose the HTML email body."""

import datetime as dt
import html
import json
import logging
from pathlib import Path
from typing import NamedTuple

import funfacts
from charts import ChartEntry
from recipients import Recipient
from variety import pick

log = logging.getLogger(__name__)

TEMPLATE_DIR = Path("letter_templates")
IMAGE_DIR = Path("images")

# Bundled fallback images, used when the approved pool is empty (specs/005)
IMAGE_PATHS = (
    IMAGE_DIR / "small_bday1.png",
    IMAGE_DIR / "small_bday2.png",
    IMAGE_DIR / "small_bday3.png",
)
# Owner-approved Pixabay pool, built with curate_images.py (specs/005)
CATALOG_FILE = IMAGE_DIR / "catalog.json"
POOL_DIR = IMAGE_DIR / "pool"


class ImageOption(NamedTuple):
    identity: str          # "pixabay:<id>" or the bundled file name
    path: Path
    page_url: str | None   # source page for pool images


# Texts: every letter_*.txt is a regular text, every milestone_*.txt a text
# for a round birthday that may use [AGE] (specs/005 research R6)
MILESTONES = frozenset({18, 30, 40, 50, 60, 70, 80, 90, 100})


def regular_text_paths() -> list[Path]:
    return sorted(TEMPLATE_DIR.glob("letter_*.txt"))


def milestone_text_paths() -> list[Path]:
    return sorted(TEMPLATE_DIR.glob("milestone_*.txt"))


def is_milestone(age: int) -> bool:
    return age in MILESTONES


def age_turning(person: Recipient, today: dt.date) -> int:
    return today.year - person.year


def choose_text(person: Recipient, today: dt.date,
                recent: list[str]) -> Path:
    """A milestone text on round birthdays, else a regular one; avoids the
    person's recently used texts (by file name)."""
    paths = (milestone_text_paths()
             if is_milestone(age_turning(person, today))
             else regular_text_paths())
    by_name = {path.name: path for path in paths}
    return by_name[pick(list(by_name), recent)]


def image_candidates(catalog_file: Path = CATALOG_FILE,
                     pool_dir: Path = POOL_DIR
                     ) -> tuple[list[ImageOption], bool]:
    """Approved pool images whose file exists; else the bundled images.
    The flag says whether the bundled fallback is in use."""
    options = [
        ImageOption(entry["id"], pool_dir / entry["file"],
                    entry.get("page_url"))
        for entry in _catalog_entries(catalog_file)
        if entry.get("status") == "approved"
        and (pool_dir / entry["file"]).is_file()
    ]
    if options:
        return options, False
    bundled = [ImageOption(path.name, path, None) for path in IMAGE_PATHS]
    return bundled, True


def _catalog_entries(catalog_file: Path) -> list[dict]:
    try:
        data = json.loads(catalog_file.read_text(encoding="utf-8"))
        return list(data["entries"])
    except FileNotFoundError:
        return []
    except (ValueError, KeyError, TypeError) as exc:
        log.warning("image catalog unreadable (%s) - ignoring it", exc)
        return []


def choose_image(recent: list[str], catalog_file: Path = CATALOG_FILE,
                 pool_dir: Path = POOL_DIR) -> ImageOption:
    options, _ = image_candidates(catalog_file, pool_dir)
    by_identity = {option.identity: option for option in options}
    return by_identity[pick(list(by_identity), recent)]


def fill_placeholders(text: str, firstname: str, gender: str,
                      sender: str, age: int | None = None) -> str:
    title = "Liebe" if gender == "f" else "Lieber"
    text = (text.replace("[TITLE]", title)
            .replace("[NAME]", firstname)
            .replace("[SENDER]", sender))
    if age is not None:
        text = text.replace("[AGE]", str(age))
    return text


def review_subject(firstname: str, email: str) -> str:
    """Owner-facing subject: identifies the intended recipient."""
    return f"Geburtstagsmail für {firstname} ({email})"


def render_routing_block(firstname: str, email: str) -> str:
    """Box naming the intended recipient; the owner removes it before
    forwarding the greeting (specs/002 contracts/review-email.md)."""
    recipient = html.escape(f"Für: {firstname} <{email}>")
    return (
        '<div style="border: 2px dashed #888888; background: #f2f2f2; '
        'padding: 8px 12px; margin-bottom: 16px; '
        'font-family: monospace;">'
        f"{recipient}<br>"
        "Diesen Kasten vor dem Weiterleiten entfernen."
        "</div>"
    )


def render_postscript(birthday: str, entries: list[ChartEntry]) -> str:
    """The 'top songs on your birthday' block; empty if no entries."""
    if not entries:
        return ""
    items = []
    for entry in entries:
        label = html.escape(
            f"Song: {entry.title}, Interpret: {entry.artist}")
        if entry.spotify_url:
            items.append(
                f'<li><a href="{entry.spotify_url}">{label}</a></li>')
        else:
            items.append(f"<li>{label}</li>")
    hint = ("(Falls du kein Spotify hast, kannst du die Songs sehr "
            "leicht auf www.youtube.com finden)")
    return (
        f"<p>P.S. Die 3 Top-Songs der US-Charts am {birthday} waren:"
        f"<br>{hint}</p>"
        f"<ul>{''.join(items)}</ul>"
    )


def render_fact_postscript(kind: str, born: dt.date,
                           today: dt.date) -> str:
    """A 'did you know' P.S. (contracts/email-variants.md)."""
    if kind == "fact:days":
        days = funfacts.format_number(funfacts.days_lived(born, today))
        fact = f"Heute bist du {days} Tage alt."
    elif kind == "fact:weekday":
        weekday = funfacts.weekday_of_birth(born)
        fact = f"Du bist an einem {weekday} zur Welt gekommen."
    elif kind == "fact:next_round":
        number, date = funfacts.next_round_day(born, today)
        fact = (f"Am {date:%d.%m.%Y} feierst du deinen "
                f"{funfacts.format_number(number)}. Tag!")
    else:
        raise ValueError(f"unknown fact kind: {kind}")
    return f"<p>{html.escape(f'P.S. Wusstest du? {fact}')}</p>"


def compose_html(greeting: str, postscript: str, image_cid: str,
                 leading_block: str = "") -> str:
    greeting_html = html.escape(greeting).replace("\n", "<br>")
    return (
        '<html><head><meta charset="utf-8"></head><body>'
        f"{leading_block}"
        f"<p>{greeting_html}</p>"
        f"{postscript}"
        f'<p><img src="cid:{image_cid}"></p>'
        "</body></html>"
    )
