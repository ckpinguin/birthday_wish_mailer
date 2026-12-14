"""Choose templates/images and compose the HTML email body."""

import html
import random
from pathlib import Path

from charts import ChartEntry

TEMPLATE_DIR = Path("letter_templates")
IMAGE_DIR = Path("images")

# The rotation: each greeting picks one of these at random, all equally
# likely. Adding a template or image means adding it here.
TEMPLATE_PATHS = (
    TEMPLATE_DIR / "letter_1.txt",
    TEMPLATE_DIR / "letter_2.txt",
    TEMPLATE_DIR / "letter_3.txt",
)
IMAGE_PATHS = (
    IMAGE_DIR / "small_bday1.png",
    IMAGE_DIR / "small_bday2.png",
    IMAGE_DIR / "small_bday3.png",
)


def choose_template_path() -> Path:
    return random.choice(TEMPLATE_PATHS)


def choose_image_path() -> Path:
    return random.choice(IMAGE_PATHS)


def fill_placeholders(text: str, firstname: str, gender: str,
                      sender: str) -> str:
    title = "Liebe" if gender == "f" else "Lieber"
    return (text.replace("[TITLE]", title)
            .replace("[NAME]", firstname)
            .replace("[SENDER]", sender))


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
