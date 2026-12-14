"""Variety helpers: choose without recent repeats, and remember what each
recipient got (specs/005 research R7, R8)."""

import datetime as dt
import json
import logging
import os
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import NamedTuple

log = logging.getLogger(__name__)

# Personal data (recipient addresses) - gitignored, never committed
HISTORY_FILE = Path(".greeting_history.json")
HISTORY_TEST_FILE = Path(".greeting_history.test.json")
KEEP = 3   # greetings remembered per recipient (FR-007)


def pick(options: list[str], recent: list[str]) -> str:
    """A random option not used recently; if all were, the one whose last
    use lies furthest back. `recent` is ordered oldest first."""
    fresh = [option for option in options if option not in recent]
    if fresh:
        return random.choice(fresh)

    def last_use(option: str) -> int:
        return max(i for i, used in enumerate(recent) if used == option)

    return min(options, key=last_use)


@dataclass(frozen=True)
class Choice:
    """What one greeting used: image identity, text file name, extra kind."""
    image: str
    text: str
    extra: str | None


class Recent(NamedTuple):
    """One recipient's recent choices per dimension, oldest first."""
    images: list[str]
    texts: list[str]
    extras: list[str]


class GreetingHistory:
    def __init__(self, path: Path, data: dict[str, list[dict]]):
        self.path = path
        self.data = data

    @classmethod
    def load(cls, path: Path) -> "GreetingHistory":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not all(
                    isinstance(entries, list) for entries in data.values()):
                raise ValueError("unexpected structure")
        except FileNotFoundError:
            data = {}
        except ValueError as exc:
            log.warning("greeting history unreadable (%s) - starting empty",
                        exc)
            data = {}
        return cls(path, data)

    def recent(self, email: str) -> Recent:
        # skip malformed entries rather than failing the greeting
        entries = [entry for entry in self.data.get(_key(email), [])
                   if isinstance(entry, dict)]
        return Recent(
            images=[entry["image"] for entry in entries if entry.get("image")],
            texts=[entry["text"] for entry in entries if entry.get("text")],
            extras=[entry["extra"] for entry in entries if entry.get("extra")],
        )

    def record(self, email: str, choice: Choice, date: dt.date) -> None:
        entries = self.data.setdefault(_key(email), [])
        entries.append({"date": date.isoformat(), **asdict(choice)})
        del entries[:-KEEP]

    def save(self) -> None:
        temp = self.path.with_name(self.path.name + ".tmp")
        temp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False)
                        + "\n", encoding="utf-8")
        os.replace(temp, self.path)


def _key(email: str) -> str:
    return email.strip().lower()
