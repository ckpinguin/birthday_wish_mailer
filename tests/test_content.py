"""Email composition: placeholders, postscript, valid HTML."""

import datetime as dt
import html
import json
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

import content
from charts import ChartEntry
from recipients import Recipient

TEMPLATE = "[TITLE] [NAME],\n\nAlles Gute!\n\n[SENDER]"


def test_feminine_salutation():
    text = content.fill_placeholders(TEMPLATE, "Anna", "f", "Chris")
    assert text.startswith("Liebe Anna,")


def test_masculine_salutation():
    text = content.fill_placeholders(TEMPLATE, "Ben", "m", "Chris")
    assert text.startswith("Lieber Ben,")


def test_no_placeholder_survives():
    text = content.fill_placeholders(TEMPLATE, "Anna", "f", "Chris")
    for token in ("[TITLE]", "[NAME]", "[SENDER]"):
        assert token not in text


def test_postscript_with_and_without_links():
    entries = [
        ChartEntry("Song A", "Artist A", "https://open.spotify.com/a"),
        ChartEntry("Song B & C", "Artist B", None),
    ]
    ps = content.render_postscript("5.3.1990", entries)
    assert "5.3.1990" in ps
    assert '<a href="https://open.spotify.com/a">' in ps
    assert "Song B &amp; C" in ps  # escaped, and rendered without a link
    assert ps.count("<li>") == 2 and ps.count("<a ") == 1


def test_postscript_empty_without_entries():
    assert content.render_postscript("5.3.1990", []) == ""


def test_compose_html_structure():
    greeting = content.fill_placeholders(TEMPLATE, "Anna", "f", "Chris")
    ps = content.render_postscript(
        "5.3.1990", [ChartEntry("T", "A", "https://open.spotify.com/t")])
    html_body = content.compose_html(greeting, ps, "test-cid")

    assert "\n" not in html_body.split("<body>")[1].split("<ul>")[0]
    soup = BeautifulSoup(html_body, "html.parser")
    assert soup.find("img")["src"] == "cid:test-cid"
    assert soup.find("ul") is not None
    assert "Liebe Anna," in soup.get_text()
    # the legacy composer emitted a malformed '</p' - guard against it
    assert "</p " not in html_body and "</p<" not in html_body


def test_compose_html_without_postscript():
    html_body = content.compose_html("Hallo", "", "cid-x")
    assert "<ul>" not in html_body
    assert 'src="cid:cid-x"' in html_body


def test_review_subject_names_person_and_address():
    subject = content.review_subject("Anna", "anna@example.org")
    assert subject == "Geburtstagsmail für Anna (anna@example.org)"


def test_routing_block_shows_escaped_plain_text_address():
    block = content.render_routing_block("A & B", "a+b@example.org")
    assert "A &amp; B" in block
    assert "a+b@example.org" in block
    assert "&lt;a+b@example.org&gt;" in block  # not a live angle-tag
    assert "mailto:" not in block
    assert "Diesen Kasten vor dem Weiterleiten entfernen." in block


def test_routing_block_is_visually_separated():
    block = content.render_routing_block("Anna", "anna@example.org")
    soup = BeautifulSoup(block, "html.parser")
    style = soup.find("div")["style"]
    assert "border" in style and "background" in style


def test_compose_html_places_routing_block_first():
    block = content.render_routing_block("Anna", "anna@example.org")
    html_body = content.compose_html("Hallo", "", "cid-x", block)
    body_content = html_body.split("<body>")[1]
    assert body_content.startswith(block)


def test_compose_html_unchanged_without_routing_block():
    # FR-006: the greeting document must stay byte-identical to the
    # pre-feature composer output when no leading block is given
    html_body = content.compose_html("Liebe Anna,\nAlles Gute!", "", "cid-x")
    assert html_body == (
        '<html><head><meta charset="utf-8"></head><body>'
        "<p>Liebe Anna,<br>Alles Gute!</p>"
        '<p><img src="cid:cid-x"></p>'
        "</body></html>"
    )


def test_stripping_routing_block_restores_original_document():
    block = content.render_routing_block("Anna", "anna@example.org")
    with_block = content.compose_html("Hallo", "", "cid-x", block)
    without_block = content.compose_html("Hallo", "", "cid-x")
    assert with_block.replace(block, "") == without_block


# --- rotation candidates (specs/004 data-model.md: Rotation candidates) --

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_image_candidates_are_the_three_small_pngs():
    assert content.IMAGE_PATHS == tuple(
        Path("images") / f"small_bday{n}.png" for n in (1, 2, 3))


def test_every_bundled_image_exists_in_the_repo():
    for path in content.IMAGE_PATHS:
        assert (REPO_ROOT / path).is_file(), path


# --- texts (specs/005 data-model.md: GreetingText) -------------------------

def person_born(year):
    return Recipient("Anna", "f", "anna@example.org", year, 3, 5)


TODAY = dt.date(2026, 3, 5)


def test_regular_texts_are_discovered(monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    paths = content.regular_text_paths()
    assert len(paths) >= 10
    assert all(path.name.startswith("letter_") for path in paths)
    assert paths == sorted(paths)


def test_milestone_texts_are_discovered_and_name_the_age(monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    paths = content.milestone_text_paths()
    assert len(paths) >= 3
    for path in paths:
        assert "[AGE]" in path.read_text(encoding="utf-8"), path


@pytest.mark.parametrize("age", sorted(content.MILESTONES))
def test_milestone_ages(age):
    assert content.is_milestone(age)
    assert not content.is_milestone(age + 1)


def test_milestone_birthday_gets_a_milestone_text(monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    for _ in range(20):
        path = content.choose_text(person_born(1986), TODAY, [])   # 40
        assert path.name.startswith("milestone_")


def test_regular_birthday_gets_a_regular_text(monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    for _ in range(20):
        path = content.choose_text(person_born(1992), TODAY, [])   # 34
        assert path.name.startswith("letter_")


def test_text_choice_avoids_recent_texts(monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    names = [path.name for path in content.regular_text_paths()]
    recent = names[:-1]   # all but one used recently
    for _ in range(20):
        path = content.choose_text(person_born(1992), TODAY, recent)
        assert path.name == names[-1]


def test_age_placeholder_is_filled():
    text = content.fill_placeholders("Zum [AGE]. Geburtstag, [NAME]!",
                                     "Anna", "f", "Chris", age=40)
    assert text == "Zum 40. Geburtstag, Anna!"


@pytest.mark.parametrize("gender", ["f", "m"])
def test_no_placeholder_survives_in_any_template(monkeypatch, gender):
    monkeypatch.chdir(REPO_ROOT)
    for path in content.regular_text_paths() + content.milestone_text_paths():
        filled = content.fill_placeholders(
            path.read_text(encoding="utf-8"), "Anna", gender, "Chris",
            age=40)
        assert "[" not in filled and "]" not in filled, path
        assert "ß" not in filled, path   # Swiss spelling


# --- image pool (specs/005 data-model.md: Image candidates at send time) --

def write_pool(tmp_path, entries, files):
    pool = tmp_path / "pool"
    pool.mkdir()
    for name in files:
        (pool / name).write_bytes(b"img")
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps({"version": 1, "entries": entries}),
                       encoding="utf-8")
    return catalog, pool


def entry(n, status):
    return {"id": f"pixabay:{n}", "file": f"{n}.jpg", "status": status,
            "page_url": f"https://pixabay.com/photos/x-{n}/"}


def test_only_approved_images_with_files_are_candidates(tmp_path):
    catalog, pool = write_pool(
        tmp_path,
        [entry(1, "approved"), entry(2, "candidate"), entry(3, "rejected"),
         entry(4, "excluded"), entry(5, "approved")],
        files=["1.jpg", "2.jpg", "3.jpg", "4.jpg"])   # 5.jpg missing
    options, used_fallback = content.image_candidates(catalog, pool)
    assert used_fallback is False
    assert [option.identity for option in options] == ["pixabay:1"]
    assert options[0].path == pool / "1.jpg"
    assert options[0].page_url == "https://pixabay.com/photos/x-1/"


@pytest.mark.parametrize("setup", ["no catalog", "nothing approved",
                                   "broken catalog"])
def test_bundled_images_are_the_fallback(tmp_path, setup):
    catalog, pool = tmp_path / "catalog.json", tmp_path / "pool"
    if setup == "nothing approved":
        catalog, pool = write_pool(tmp_path, [entry(1, "rejected")], [])
    elif setup == "broken catalog":
        catalog.write_text("{not json", encoding="utf-8")
    options, used_fallback = content.image_candidates(catalog, pool)
    assert used_fallback is True
    assert [option.path for option in options] == list(content.IMAGE_PATHS)
    assert [option.identity for option in options] == [
        "small_bday1.png", "small_bday2.png", "small_bday3.png"]


def test_choose_image_avoids_recent_pool_images(tmp_path):
    catalog, pool = write_pool(
        tmp_path, [entry(1, "approved"), entry(2, "approved")],
        files=["1.jpg", "2.jpg"])
    for _ in range(30):
        chosen = content.choose_image(["pixabay:1"], catalog, pool)
        assert chosen.identity == "pixabay:2"


# --- fun-fact P.S. (specs/005 contracts/email-variants.md) ---------------

FACT_BIRTH = dt.date(1990, 3, 5)
FACT_TODAY = dt.date(2026, 12, 14)


@pytest.mark.parametrize("kind, sentence", [
    ("fact:days", "P.S. Wusstest du? Heute bist du 13'433 Tage alt."),
    ("fact:weekday",
     "P.S. Wusstest du? Du bist an einem Montag zur Welt gekommen."),
    ("fact:next_round",
     "P.S. Wusstest du? Am 03.07.2028 feierst du deinen 14'000. Tag!"),
])
def test_fact_postscript_wording(kind, sentence):
    rendered = content.render_fact_postscript(kind, FACT_BIRTH, FACT_TODAY)
    assert rendered == f"<p>{html.escape(sentence)}</p>"


def test_unknown_fact_kind_is_rejected():
    with pytest.raises(ValueError):
        content.render_fact_postscript("fact:nope", FACT_BIRTH, FACT_TODAY)
