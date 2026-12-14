"""Choosing without recent repeats, and the greeting history (specs/005)."""

import datetime as dt
import json

import pytest

from variety import Choice, GreetingHistory, Recent, pick


def test_empty_history_picks_any_option():
    options = ["a", "b", "c"]
    for _ in range(50):
        assert pick(options, []) in options


def test_recent_options_are_avoided_while_others_are_free():
    for _ in range(200):
        assert pick(["a", "b", "c"], ["a"]) in ("b", "c")
        assert pick(["a", "b", "c"], ["a", "c"]) == "b"


def test_all_recent_falls_back_to_least_recently_used():
    assert pick(["a", "b"], ["b", "a"]) == "b"
    assert pick(["a", "b", "c"], ["c", "a", "b", "a"]) == "c"


def test_single_option_is_always_returned():
    assert pick(["only"], ["only"]) == "only"


def test_unknown_recent_entries_are_ignored():
    for _ in range(50):
        assert pick(["a", "b"], ["gone", "a"]) == "b"


# --- greeting history (specs/005 data-model.md: GreetingHistory) ---------

def choice(n):
    return Choice(image=f"img{n}", text=f"letter_{n}.txt", extra=f"fact:{n}")


def test_missing_history_file_is_empty(tmp_path):
    history = GreetingHistory.load(tmp_path / "none.json")
    assert history.recent("anna@example.org") == Recent([], [], [])


@pytest.mark.parametrize("content", ["{not json", "[1, 2]",
                                     '{"a@example.org": "oops"}'])
def test_unreadable_history_starts_empty_with_warning(tmp_path, caplog,
                                                      content):
    path = tmp_path / "history.json"
    path.write_text(content, encoding="utf-8")
    history = GreetingHistory.load(path)
    assert history.recent("a@example.org") == Recent([], [], [])
    assert "greeting history unreadable" in caplog.text


def test_record_keeps_last_three_newest_last(tmp_path):
    history = GreetingHistory.load(tmp_path / "history.json")
    for n in range(1, 5):
        history.record("anna@example.org", choice(n),
                       dt.date(2020 + n, 3, 5))
    recent = history.recent("anna@example.org")
    assert recent.images == ["img2", "img3", "img4"]
    assert recent.texts == ["letter_2.txt", "letter_3.txt", "letter_4.txt"]
    assert recent.extras == ["fact:2", "fact:3", "fact:4"]


def test_email_key_ignores_case_and_spaces(tmp_path):
    history = GreetingHistory.load(tmp_path / "history.json")
    history.record(" Anna@Example.org ", choice(1), dt.date(2026, 3, 5))
    assert history.recent("anna@example.org").images == ["img1"]


def test_no_extra_is_not_part_of_recent_extras(tmp_path):
    history = GreetingHistory.load(tmp_path / "history.json")
    history.record("a@example.org", Choice("img", "t.txt", None),
                   dt.date(2026, 1, 1))
    assert history.recent("a@example.org").extras == []


def test_save_round_trips_atomically(tmp_path):
    path = tmp_path / "history.json"
    history = GreetingHistory.load(path)
    history.record("anna@example.org", choice(1), dt.date(2026, 3, 5))
    history.save()
    assert [p.name for p in tmp_path.iterdir()] == ["history.json"]
    reloaded = GreetingHistory.load(path)
    assert reloaded.recent("anna@example.org").texts == ["letter_1.txt"]
    stored = json.loads(path.read_text(encoding="utf-8"))
    assert stored["anna@example.org"][0]["date"] == "2026-03-05"


def test_malformed_entries_are_skipped(tmp_path):
    path = tmp_path / "history.json"
    path.write_text(json.dumps({"a@example.org": [
        "junk", {"date": "2025-01-01"},
        {"date": "2026-01-01", "image": "img1", "text": "t.txt",
         "extra": None}]}), encoding="utf-8")
    recent = GreetingHistory.load(path).recent("a@example.org")
    assert recent == Recent(["img1"], ["t.txt"], [])


# --- variety over the years (specs/005 SC-003) ---------------------------

def test_three_years_without_consecutive_repeats(tmp_path):
    images = [f"pixabay:{n}" for n in range(30)]
    texts = [f"letter_{n}.txt" for n in range(1, 12)]
    people = [f"person{n}@example.org" for n in range(10)]
    path = tmp_path / "history.json"
    previous = {}
    for year in (2026, 2027, 2028):
        history = GreetingHistory.load(path)
        for email in people:
            recent = history.recent(email)
            chosen = Choice(pick(images, recent.images),
                            pick(texts, recent.texts), None)
            if email in previous:
                assert chosen.image != previous[email].image
                assert chosen.text != previous[email].text
            previous[email] = chosen
            history.record(email, chosen, dt.date(year, 3, 5))
        history.save()
