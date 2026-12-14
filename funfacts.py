"""Little facts about a person's life so far, from the birth date alone
(specs/005 research R9). No network, no locale: always German, Swiss-style
numbers (12'345)."""

import datetime as dt

from recipients import Recipient

FACT_KINDS = ("fact:days", "fact:weekday", "fact:next_round")
ROUND_DAYS = 1000
WEEKDAYS = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag",
            "Samstag", "Sonntag")


def birth_date(person: Recipient, today: dt.date) -> dt.date | None:
    """The birth date, or None if it is no real date or lies ahead."""
    try:
        born = dt.date(person.year, person.month, person.day)
    except ValueError:
        return None
    return born if born <= today else None


def days_lived(born: dt.date, today: dt.date) -> int:
    return (today - born).days


def weekday_of_birth(born: dt.date) -> str:
    return WEEKDAYS[born.weekday()]


def next_round_day(born: dt.date, today: dt.date) -> tuple[int, dt.date]:
    """The next multiple of 1000 days after today, and its date."""
    number = (days_lived(born, today) // ROUND_DAYS + 1) * ROUND_DAYS
    return number, born + dt.timedelta(days=number)


def format_number(number: int) -> str:
    return f"{number:,}".replace(",", "'")
