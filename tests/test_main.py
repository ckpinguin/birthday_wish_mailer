"""Run orchestration: routing, exit codes, partial failures (specs/004).

These checks pin the invariants in
specs/004-project-health-review/contracts/run-invariants.md - above all,
that a birthday person's address is never used as a mail recipient.
All offline: no network, no SMTP connection, no real addresses.
"""

import datetime as dt
from pathlib import Path
from types import SimpleNamespace

import pytest

import charts
import mailer
import main
import recipients
import variety
from charts import ChartEntry
from config import AppConfig, ConfigError
from variety import Choice, GreetingHistory

REPO_ROOT = Path(__file__).resolve().parent.parent

OWNER = "owner@example.org"
TEST_RECIPIENT = "test@example.org"
BCC = "bcc@example.org"


def make_config(**overrides) -> AppConfig:
    values = dict(
        mailhost="mail.example.org",
        port=587,
        login="login",
        password="password",
        from_addr="from@example.org",
        sender="Chris",
        bcc_addr=BCC,
        test_recipient=TEST_RECIPIENT,
        owner_recipient=OWNER,
    )
    values.update(overrides)
    return AppConfig(**values)


def due_person(firstname: str, email: str, year: int = 1990,
               day_offset: int = 0) -> recipients.Recipient:
    """A recipient whose birthday is today (or offset by some days)."""
    date = dt.date.today() + dt.timedelta(days=day_offset)
    return recipients.Recipient(firstname=firstname, gender="f", email=email,
                                year=year, month=date.month, day=date.day)


ANNA = "anna@example.org"
BEN = "ben@example.org"


@pytest.fixture(autouse=True)
def history_files(tmp_path, monkeypatch):
    """Every test gets its own history files: no test may create
    .greeting_history*.json in the repo root (specs/005 T018)."""
    files = SimpleNamespace(real=tmp_path / "history.json",
                            test=tmp_path / "history.test.json")
    monkeypatch.setattr(variety, "HISTORY_FILE", files.real)
    monkeypatch.setattr(variety, "HISTORY_TEST_FILE", files.test)
    return files


@pytest.fixture
def harness(monkeypatch):
    """Replace config, CSV loading and sending at the module boundaries.

    Set `harness.config`, `harness.people` and `harness.failing` before
    calling main.run(); inspect `harness.sends` afterwards.
    """
    state = SimpleNamespace(config=make_config(), people=[], failing=set(),
                            sends=[], recents={})

    def fake_load_config():
        return state.config

    def fake_load_recipients(path):
        return list(state.people)

    def fake_send_to_person(person, config, to_addr, recent):
        state.sends.append((person, to_addr))
        state.recents[person.email] = recent
        if person.email in state.failing:
            raise RuntimeError("simulated SMTP failure")
        return Choice(image=f"img-{person.firstname}",
                      text="letter_1.txt", extra="fact:days")

    monkeypatch.setattr(main, "load_config", fake_load_config)
    monkeypatch.setattr(recipients, "load_recipients", fake_load_recipients)
    monkeypatch.setattr(main, "send_to_person", fake_send_to_person)
    return state


# --- routing (data-model.md: Routing rule) -------------------------------

def test_real_mode_single_person_goes_to_owner_only(harness):
    harness.people = [due_person("Anna", ANNA)]
    assert main.run(test_mode=False) == 0
    assert [to_addr for _, to_addr in harness.sends] == [OWNER]


def test_real_mode_never_addresses_birthday_people(harness):
    harness.people = [due_person("Anna", ANNA), due_person("Ben", BEN)]
    assert main.run(test_mode=False) == 0
    assert len(harness.sends) == 2
    for person, to_addr in harness.sends:
        assert to_addr == OWNER
        assert to_addr != person.email


def test_test_mode_goes_to_test_recipient(harness):
    harness.people = [due_person("Anna", ANNA), due_person("Ben", BEN)]
    assert main.run(test_mode=True) == 0
    assert [to_addr for _, to_addr in harness.sends] == [TEST_RECIPIENT] * 2


def test_test_mode_falls_back_to_bcc_address(harness):
    harness.config = make_config(test_recipient=None)
    harness.people = [due_person("Anna", ANNA)]
    assert main.run(test_mode=True) == 0
    assert [to_addr for _, to_addr in harness.sends] == [BCC]


# --- exit codes (contracts/run-invariants.md: Exit codes) ----------------

def test_config_error_exits_1_without_sending(harness, monkeypatch):
    def broken_config():
        raise ConfigError("config file not found: .secret.json")

    monkeypatch.setattr(main, "load_config", broken_config)
    harness.people = [due_person("Anna", ANNA)]
    assert main.run(test_mode=False) == 1
    assert harness.sends == []


def test_unreadable_csv_exits_1_without_sending(harness, monkeypatch):
    def missing_csv(path):
        raise FileNotFoundError(path)

    monkeypatch.setattr(recipients, "load_recipients", missing_csv)
    assert main.run(test_mode=False) == 1
    assert harness.sends == []


def test_real_mode_without_owner_exits_1_without_sending(harness):
    harness.config = make_config(owner_recipient=None)
    harness.people = [due_person("Anna", ANNA)]
    assert main.run(test_mode=False) == 1
    assert harness.sends == []


def test_test_mode_without_any_test_address_exits_1(harness):
    harness.config = make_config(test_recipient=None, bcc_addr=None)
    harness.people = [due_person("Anna", ANNA)]
    assert main.run(test_mode=True) == 1
    assert harness.sends == []


def test_nobody_due_exits_0_without_sending(harness):
    harness.people = [due_person("Anna", ANNA, day_offset=-1)]
    assert main.run(test_mode=False) == 0
    assert harness.sends == []


def test_all_sends_succeed_exits_0(harness):
    harness.people = [due_person("Anna", ANNA), due_person("Ben", BEN)]
    assert main.run(test_mode=False) == 0
    assert len(harness.sends) == 2


def test_partial_failure_exits_2_and_continues(harness):
    harness.people = [due_person("Anna", ANNA), due_person("Ben", BEN)]
    harness.failing = {ANNA}
    assert main.run(test_mode=False) == 2
    assert [person.email for person, _ in harness.sends] == [ANNA, BEN]


# --- end to end through the real composition path (research R2) ---------

class FakeSMTP:
    """Stands in for smtplib.SMTP: records messages, opens no socket."""

    sent: list = []

    def __init__(self, host, port):
        self.host = host
        self.port = port

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def starttls(self):
        pass

    def login(self, user, password):
        pass

    def send_message(self, message):
        FakeSMTP.sent.append(message)


def test_real_run_end_to_end_addresses_owner_only(monkeypatch,
                                                  history_files):
    FakeSMTP.sent = []
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)

    def fake_charts(birth_date):
        return [ChartEntry("Song A", "Artist A"),
                ChartEntry("Song B", "Artist B"),
                ChartEntry("Song C", "Artist C")]

    monkeypatch.setattr(charts, "fetch_top_three", fake_charts)
    monkeypatch.chdir(REPO_ROOT)  # templates and images are CWD-relative
    people = [due_person("Anna", ANNA, year=1950),
              due_person("Ben", BEN, year=1990)]
    monkeypatch.setattr(main, "load_config", make_config)
    monkeypatch.setattr(recipients, "load_recipients",
                        lambda path: list(people))

    assert main.run(test_mode=False) == 0
    assert len(FakeSMTP.sent) == 2
    for message, person in zip(FakeSMTP.sent, people):
        assert message["To"] == OWNER
        recipient_headers = " ".join(
            value for header in ("To", "Cc", "Bcc")
            for value in message.get_all(header, []))
        assert ANNA not in recipient_headers
        assert BEN not in recipient_headers
        # the intended address is shown for review, by design (specs/002)
        assert person.email in message["Subject"]
    # every greeting carried a P.S. and was remembered (specs/005 FR-014)
    history = GreetingHistory.load(history_files.real)
    for person in people:
        recent = history.recent(person.email)
        assert len(recent.images) == 1 and len(recent.extras) == 1


# --- greeting history (specs/005 US2) -------------------------------------

def test_real_run_records_history_in_real_file_only(harness, history_files):
    harness.people = [due_person("Anna", ANNA)]
    assert main.run(test_mode=False) == 0
    history = GreetingHistory.load(history_files.real)
    assert history.recent(ANNA).images == ["img-Anna"]
    assert not history_files.test.exists()


def test_test_run_leaves_real_history_untouched(harness, history_files):
    history_files.real.write_text('{"anna@example.org": []}\n',
                                  encoding="utf-8")
    before = history_files.real.read_bytes()
    harness.people = [due_person("Anna", ANNA)]
    assert main.run(test_mode=True) == 0
    assert history_files.real.read_bytes() == before
    assert GreetingHistory.load(history_files.test).recent(ANNA).images == [
        "img-Anna"]


def test_failed_send_is_not_recorded(harness, history_files):
    harness.people = [due_person("Anna", ANNA), due_person("Ben", BEN)]
    harness.failing = {ANNA}
    assert main.run(test_mode=False) == 2
    history = GreetingHistory.load(history_files.real)
    assert history.recent(ANNA).images == []
    assert history.recent(BEN).images == ["img-Ben"]


def test_send_gets_the_persons_stored_history(harness, history_files):
    stored = GreetingHistory.load(history_files.real)
    stored.record(ANNA, Choice("old-img", "letter_2.txt", "charts"),
                  dt.date(2025, 1, 1))
    stored.save()
    harness.people = [due_person("Anna", ANNA), due_person("Ben", BEN)]
    main.run(test_mode=False)
    assert harness.recents[ANNA].images == ["old-img"]
    assert harness.recents[ANNA].texts == ["letter_2.txt"]
    assert harness.recents[BEN].images == []


def test_each_greeting_logs_its_choice(harness, caplog):
    harness.people = [due_person("Anna", ANNA)]
    with caplog.at_level("INFO"):
        main.run(test_mode=False)
    assert ("greeting for Anna: text=letter_1.txt image=img-Anna "
            "extra=fact:days") in caplog.text


# --- extras (specs/005 US4) -------------------------------------------------

FACTS = ["fact:days", "fact:weekday", "fact:next_round"]
TODAY = dt.date(2026, 12, 14)


def born(year, month=3, day=5):
    return recipients.Recipient("Anna", "f", ANNA, year, month, day)


def stub_charts(monkeypatch, result):
    def fake(birth_date):
        if isinstance(result, Exception):
            raise result
        return result
    monkeypatch.setattr(charts, "fetch_top_three", fake)


def test_before_1958_never_gets_charts(monkeypatch):
    stub_charts(monkeypatch, AssertionError("must not be called"))
    for _ in range(30):
        kind, postscript = main.build_extra(born(1950), TODAY, [])
        assert kind in FACTS
        assert "Wusstest du?" in postscript


def test_charts_when_chosen_and_available(monkeypatch):
    stub_charts(monkeypatch, [ChartEntry("Song A", "Artist A")])
    kind, postscript = main.build_extra(born(1990), TODAY, FACTS)  # facts used
    assert kind == "charts"
    assert "Top-Songs" in postscript


def test_failed_charts_fall_back_to_a_fact(monkeypatch, caplog):
    stub_charts(monkeypatch, charts.ChartsError("layout changed"))
    with caplog.at_level("INFO"):
        kind, postscript = main.build_extra(born(1990), TODAY, FACTS)
    assert kind == "fact:days"   # least recently used fact
    assert "Wusstest du?" in postscript
    assert "charts unavailable - using fact:days instead" in caplog.text


def test_unusable_birth_date_gets_no_extra():
    assert main.build_extra(born(1990, 2, 30), TODAY, []) == (None, "")
