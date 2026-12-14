"""Fun facts from the birth date alone (specs/005 research R9)."""

import datetime as dt

import pytest

import funfacts
from recipients import Recipient

BIRTH = dt.date(1990, 3, 5)
TODAY = dt.date(2026, 12, 14)   # test vector, contracts/email-variants.md


def test_days_lived_vector():
    assert funfacts.days_lived(BIRTH, TODAY) == 13433
    assert funfacts.format_number(13433) == "13'433"


def test_weekday_of_birth_vector():
    assert funfacts.weekday_of_birth(BIRTH) == "Montag"


def test_next_round_day_vector():
    assert funfacts.next_round_day(BIRTH, TODAY) == (
        14000, dt.date(2028, 7, 3))


def test_exact_multiple_points_to_the_next_one():
    today = BIRTH + dt.timedelta(days=13000)
    assert funfacts.next_round_day(BIRTH, today)[0] == 14000


@pytest.mark.parametrize("number, text", [
    (0, "0"), (999, "999"), (1000, "1'000"), (36525, "36'525"),
    (1234567, "1'234'567")])
def test_format_number(number, text):
    assert funfacts.format_number(number) == text


def test_weekday_names_are_german_for_every_day():
    names = {funfacts.weekday_of_birth(dt.date(2026, 12, day))
             for day in range(14, 21)}
    assert names == {"Montag", "Dienstag", "Mittwoch", "Donnerstag",
                     "Freitag", "Samstag", "Sonntag"}


def person(year, month, day):
    return Recipient("Anna", "f", "anna@example.org", year, month, day)


def test_valid_birth_date():
    assert funfacts.birth_date(person(1990, 3, 5), TODAY) == BIRTH


@pytest.mark.parametrize("year, month, day", [
    (1990, 2, 30),    # no such date
    (2030, 1, 1),     # in the future
])
def test_unusable_birth_date_gives_none(year, month, day):
    assert funfacts.birth_date(person(year, month, day), TODAY) is None
