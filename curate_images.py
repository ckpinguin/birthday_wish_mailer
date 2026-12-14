"""Build the owner-approved birthday image pool from Pixabay (specs/005).

Usage (from the repo root, with the project venv):
    python curate_images.py fetch [--per-term N]   # download candidates
    (delete the ones you don't want in images/candidates/, e.g. in Finder)
    python curate_images.py approve                # keep the rest
    python curate_images.py exclude ID             # retire an approved image
    python curate_images.py sync                   # re-download missing files

Sending greetings never runs this and never contacts Pixabay. The image files
stay out of git (Pixabay licence); images/catalog.json records the decisions.
"""

import argparse
import datetime as dt
import html
import json
import os
import shutil
import sys

import requests

from config import ConfigError, load_config
from content import CATALOG_FILE as CATALOG
from content import IMAGE_DIR
from content import POOL_DIR as POOL

CANDIDATES = IMAGE_DIR / "candidates"
API_URL = "https://pixabay.com/api/"
LICENCE = "Pixabay Content License"
REQUEST_TIMEOUT = 30
MAX_BYTES = 500 * 1024          # FR-006
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
SEARCH_TERMS = (
    "birthday cake",
    "birthday balloons",
    "birthday candles",
    "birthday gift",
    "confetti",
    "birthday flowers",
)
# Pre-filter: the owner wants no identifiable people (FR-002, research R4)
PERSON_WORDS = {
    "people", "person", "woman", "women", "man", "men", "girl", "boy",
    "child", "children", "kid", "kids", "baby", "family", "couple",
    "portrait",
}


# --- catalog ------------------------------------------------------------

def load_catalog() -> dict:
    if not CATALOG.exists():
        return {"version": 1, "entries": []}
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def save_catalog(catalog: dict) -> None:
    catalog["entries"].sort(key=lambda entry: entry["id"])
    CATALOG.parent.mkdir(parents=True, exist_ok=True)
    temp = CATALOG.with_suffix(".json.tmp")
    temp.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    os.replace(temp, CATALOG)


def catalog_id(pixabay_id) -> str:
    return f"pixabay:{pixabay_id}"


# --- fetch --------------------------------------------------------------

def fetch(api_key: str, per_term: int = 10,
          terms: tuple[str, ...] | list[str] = SEARCH_TERMS) -> int:
    """Download new candidates for review; returns how many were added."""
    catalog = load_catalog()
    known = {entry["id"] for entry in catalog["entries"]}
    CANDIDATES.mkdir(parents=True, exist_ok=True)
    added = 0
    try:
        for term in terms:
            added += _fetch_term(api_key, term, per_term, catalog, known)
    finally:
        save_catalog(catalog)
        write_review_sheet(catalog)
    return added


def _fetch_term(api_key, term, per_term, catalog, known) -> int:
    hits = search(api_key, {
        "q": term,
        "image_type": "photo",
        "safesearch": "true",
        "min_width": 600,
        "per_page": min(200, max(3, per_term * 3)),
    })
    added = 0
    for hit in hits:
        if added >= per_term:
            break
        entry_id = catalog_id(hit["id"])
        extension = hit["webformatURL"].rsplit(".", 1)[-1].lower()
        if (entry_id in known or extension not in ALLOWED_EXTENSIONS
                or shows_people(hit["tags"])):
            continue
        content = download(hit["webformatURL"])
        if len(content) > MAX_BYTES:
            continue
        file_name = f"{hit['id']}.{extension}"
        (CANDIDATES / file_name).write_bytes(content)
        catalog["entries"].append({
            "id": entry_id,
            "page_url": hit["pageURL"],
            "tags": hit["tags"],
            "licence": LICENCE,
            "file": file_name,
            "query": term,
            "status": "candidate",
            "reviewed_on": None,
        })
        known.add(entry_id)
        added += 1
    print(f"{term}: {added} new candidate(s)")
    return added


def shows_people(tags: str) -> bool:
    words = {word.strip().lower() for word in tags.split(",")}
    return bool(words & PERSON_WORDS)


def search(api_key: str, params: dict) -> list[dict]:
    response = requests.get(API_URL, params={"key": api_key, **params},
                            timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json().get("hits", [])


def download(url: str) -> bytes:
    response = requests.get(url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.content


def write_review_sheet(catalog: dict) -> None:
    cards = []
    for entry in catalog["entries"]:
        if entry["status"] != "candidate":
            continue
        cards.append(
            '<div class="card">'
            f'<img src="{html.escape(entry["file"])}">'
            f'<p><b>{html.escape(entry["file"])}</b><br>'
            f'{html.escape(entry["tags"])}<br>'
            f'<a href="{html.escape(entry["page_url"])}">Quelle: Pixabay</a>'
            f' &middot; {html.escape(entry["licence"])}</p></div>')
    page = (
        '<html><head><meta charset="utf-8"><title>Bildauswahl</title>'
        "<style>body{font-family:sans-serif}"
        ".card{display:inline-block;width:320px;margin:8px;"
        "vertical-align:top}.card img{max-width:320px}</style></head><body>"
        f"<h1>{len(cards)} Kandidaten</h1>"
        "<p>Delete the files you don't want in Finder (this folder), "
        "then run <code>python curate_images.py approve</code>.</p>"
        f"{''.join(cards)}</body></html>")
    (CANDIDATES / "review.html").write_text(page, encoding="utf-8")


# --- approve / exclude ----------------------------------------------------

def approve() -> tuple[int, int]:
    """Kept candidates join the pool, deleted ones are rejected for good."""
    catalog = load_catalog()
    today = dt.date.today().isoformat()
    approved = rejected = 0
    POOL.mkdir(parents=True, exist_ok=True)
    for entry in catalog["entries"]:
        if entry["status"] != "candidate":
            continue
        candidate = CANDIDATES / entry["file"]
        if candidate.exists():
            shutil.move(candidate, POOL / entry["file"])
            entry["status"] = "approved"
            approved += 1
        else:
            entry["status"] = "rejected"
            rejected += 1
        entry["reviewed_on"] = today
    save_catalog(catalog)
    (CANDIDATES / "review.html").unlink(missing_ok=True)
    return approved, rejected


def exclude(given_id: str) -> bool:
    wanted = given_id if given_id.startswith("pixabay:") \
        else catalog_id(given_id)
    catalog = load_catalog()
    for entry in catalog["entries"]:
        if entry["id"] == wanted and entry["status"] == "approved":
            entry["status"] = "excluded"
            entry["reviewed_on"] = dt.date.today().isoformat()
            (POOL / entry["file"]).unlink(missing_ok=True)
            save_catalog(catalog)
            return True
    return False


# --- sync ---------------------------------------------------------------

def sync(api_key: str) -> tuple[int, int]:
    """Download approved images missing locally (fresh clone, server)."""
    POOL.mkdir(parents=True, exist_ok=True)
    downloaded = failed = 0
    for entry in load_catalog()["entries"]:
        target = POOL / entry["file"]
        if entry["status"] != "approved" or target.exists():
            continue
        try:
            target.write_bytes(download(find_image_url(api_key, entry)))
            downloaded += 1
        except (requests.RequestException, LookupError) as exc:
            print(f"could not restore {entry['id']}: {exc}")
            failed += 1
    return downloaded, failed


def find_image_url(api_key: str, entry: dict) -> str:
    pixabay_id = entry["id"].removeprefix("pixabay:")
    hits = search(api_key, {"id": pixabay_id})
    if not hits:   # fallback: the original query, matched by id (R1)
        hits = [hit for hit in search(api_key, {
                    "q": entry.get("query", ""), "safesearch": "true",
                    "per_page": 200})
                if str(hit["id"]) == pixabay_id]
    if not hits:
        raise LookupError("no longer available on Pixabay")
    return hits[0]["webformatURL"]


# --- command line ---------------------------------------------------------

def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Curate the birthday image pool from Pixabay")
    commands = parser.add_subparsers(dest="command", required=True)
    fetch_cmd = commands.add_parser("fetch", help="download new candidates")
    fetch_cmd.add_argument("--per-term", type=int, default=10)
    commands.add_parser("approve", help="keep the candidates still present")
    exclude_cmd = commands.add_parser("exclude",
                                      help="retire an approved image")
    exclude_cmd.add_argument("id")
    commands.add_parser("sync", help="download missing approved images")
    return parser.parse_args(argv)


def api_key_or_none() -> str | None:
    try:
        key = load_config().pixabay_api_key
    except ConfigError as exc:
        print(f"cannot read configuration: {exc}")
        return None
    if not key:
        print("PIXABAY_API_KEY is missing in .secret.json "
              "(see README, 'Image pool')")
    return key or None


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.command == "approve":
        approved, rejected = approve()
        pool_size = sum(1 for entry in load_catalog()["entries"]
                        if entry["status"] == "approved")
        print(f"approved {approved}, rejected {rejected}; "
              f"pool now holds {pool_size} image(s)")
        return 0
    if args.command == "exclude":
        if exclude(args.id):
            print(f"excluded {args.id}")
            return 0
        print(f"{args.id} is not an approved image")
        return 1

    api_key = api_key_or_none()
    if api_key is None:
        return 1
    if args.command == "fetch":
        try:
            added = fetch(api_key, per_term=args.per_term)
        except requests.RequestException as exc:
            print(f"Pixabay request failed: {exc}")
            return 1
        print(f"{added} candidate(s) ready: open {CANDIDATES / 'review.html'}")
        return 0
    downloaded, failed = sync(api_key)
    print(f"restored {downloaded} image(s), {failed} failed")
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
