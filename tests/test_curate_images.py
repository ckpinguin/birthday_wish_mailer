"""Image curation tool, fully offline (specs/005 contracts/curation-cli.md).

Runs in a temporary folder with a fake requests.get: never touches the
network or the real images/ folder.
"""

import json

import pytest

import curate_images
from config import AppConfig

API = curate_images.API_URL
JPEG = b"\xff\xd8\xff" + b"0" * 1000


def hit(image_id, tags="birthday, cake", ext="jpg"):
    return {
        "id": image_id,
        "pageURL": f"https://pixabay.com/photos/cake-{image_id}/",
        "tags": tags,
        "webformatURL": f"https://cdn.example.org/{image_id}_640.{ext}",
    }


class FakeResponse:
    def __init__(self, payload=None, content=b""):
        self._payload = payload
        self.content = content

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


class FakePixabay:
    """Answers search, id lookup and downloads; records every request."""

    def __init__(self, hits, files=None):
        self.hits = hits
        self.files = files or {}
        self.requests = []

    def get(self, url, params=None, timeout=None):
        self.requests.append((url, params))
        if url == API:
            if "id" in params:
                found = [h for h in self.hits if str(h["id"]) == params["id"]]
                return FakeResponse({"hits": found})
            return FakeResponse({"hits": self.hits})
        return FakeResponse(content=self.files.get(url, JPEG))


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "images").mkdir()
    return tmp_path


def install(monkeypatch, fake):
    monkeypatch.setattr(curate_images.requests, "get", fake.get)
    return fake


def catalog_entries():
    data = json.loads(curate_images.CATALOG.read_text(encoding="utf-8"))
    return {entry["id"]: entry for entry in data["entries"]}


def test_fetch_filters_people_size_type_and_known_ids(workspace, monkeypatch):
    big = "https://cdn.example.org/5_640.jpg"
    fake = install(monkeypatch, FakePixabay(
        hits=[hit(1), hit(2, tags="birthday, woman, cake"), hit(3, ext="gif"),
              hit(4), hit(5)],
        files={big: b"\xff" * (curate_images.MAX_BYTES + 1)}))
    curate_images.save_catalog({"version": 1, "entries": [
        {"id": "pixabay:4", "status": "rejected", "file": "4.jpg"}]})

    curate_images.fetch("key", per_term=10, terms=["birthday cake"])

    entries = catalog_entries()
    assert set(entries) == {"pixabay:1", "pixabay:4"}
    assert entries["pixabay:4"]["status"] == "rejected"   # untouched
    candidate = entries["pixabay:1"]
    assert candidate["status"] == "candidate"
    assert candidate["page_url"] == "https://pixabay.com/photos/cake-1/"
    assert candidate["licence"] == "Pixabay Content License"
    assert candidate["query"] == "birthday cake"
    assert candidate["reviewed_on"] is None
    assert (curate_images.CANDIDATES / "1.jpg").read_bytes() == JPEG
    assert not (curate_images.CANDIDATES / "5.jpg").exists()
    search = [params for url, params in fake.requests if url == API][0]
    assert search["safesearch"] == "true" and search["key"] == "key"


def test_fetch_writes_review_sheet_with_sources(workspace, monkeypatch):
    install(monkeypatch, FakePixabay(hits=[hit(1, tags="cake & candles")]))
    curate_images.fetch("key", per_term=10, terms=["birthday cake"])
    sheet = (curate_images.CANDIDATES / "review.html").read_text(
        encoding="utf-8")
    assert 'href="https://pixabay.com/photos/cake-1/"' in sheet
    assert "cake &amp; candles" in sheet
    assert "Pixabay Content License" in sheet
    assert "approve" in sheet


def test_fetch_respects_per_term_limit(workspace, monkeypatch):
    install(monkeypatch, FakePixabay(hits=[hit(n) for n in range(1, 8)]))
    curate_images.fetch("key", per_term=3, terms=["birthday cake"])
    assert len(catalog_entries()) == 3


def test_approve_keeps_present_files_and_rejects_deleted(workspace,
                                                         monkeypatch):
    install(monkeypatch, FakePixabay(hits=[hit(1), hit(2)]))
    curate_images.fetch("key", per_term=10, terms=["birthday cake"])
    (curate_images.CANDIDATES / "2.jpg").unlink()   # the owner's "no"

    approved, rejected = curate_images.approve()

    assert (approved, rejected) == (1, 1)
    entries = catalog_entries()
    assert entries["pixabay:1"]["status"] == "approved"
    assert entries["pixabay:2"]["status"] == "rejected"
    assert entries["pixabay:1"]["reviewed_on"] is not None
    assert (curate_images.POOL / "1.jpg").exists()
    assert not (curate_images.CANDIDATES / "review.html").exists()


def test_rejected_images_are_never_offered_again(workspace, monkeypatch):
    fake = install(monkeypatch, FakePixabay(hits=[hit(1)]))
    curate_images.fetch("key", per_term=10, terms=["birthday cake"])
    (curate_images.CANDIDATES / "1.jpg").unlink()
    curate_images.approve()
    downloads_before = len(fake.requests)

    curate_images.fetch("key", per_term=10, terms=["birthday cake"])

    assert catalog_entries()["pixabay:1"]["status"] == "rejected"
    new_requests = fake.requests[downloads_before:]
    assert all(url == API for url, _ in new_requests)   # nothing downloaded


@pytest.mark.parametrize("given", ["7", "pixabay:7"])
def test_exclude_removes_an_approved_image(workspace, monkeypatch, given):
    install(monkeypatch, FakePixabay(hits=[hit(7)]))
    curate_images.fetch("key", per_term=10, terms=["birthday cake"])
    curate_images.approve()

    assert curate_images.exclude(given) is True
    assert catalog_entries()["pixabay:7"]["status"] == "excluded"
    assert not (curate_images.POOL / "7.jpg").exists()


def test_exclude_unknown_id_fails(workspace):
    assert curate_images.exclude("999") is False
    assert curate_images.main(["exclude", "999"]) == 1


def test_sync_restores_missing_pool_files(workspace, monkeypatch):
    fake = install(monkeypatch, FakePixabay(hits=[hit(1), hit(2)]))
    curate_images.fetch("key", per_term=10, terms=["birthday cake"])
    curate_images.approve()
    (curate_images.POOL / "2.jpg").unlink()   # e.g. a fresh clone

    downloaded, failed = curate_images.sync("key")

    assert (downloaded, failed) == (1, 0)
    assert (curate_images.POOL / "2.jpg").exists()
    lookups = [params for url, params in fake.requests
               if url == API and "id" in params]
    assert lookups == [{"key": "key", "id": "2"}]


def test_fetch_and_sync_need_a_key(workspace, monkeypatch):
    fake = install(monkeypatch, FakePixabay(hits=[hit(1)]))
    no_key = AppConfig("h", 587, "l", "p", "f@example.org", "S")
    monkeypatch.setattr(curate_images, "load_config", lambda: no_key)
    assert curate_images.main(["fetch"]) == 1
    assert curate_images.main(["sync"]) == 1
    assert fake.requests == []


def test_catalog_is_sorted_by_id(workspace, monkeypatch):
    install(monkeypatch, FakePixabay(hits=[hit(30), hit(4), hit(100)]))
    curate_images.fetch("key", per_term=10, terms=["birthday cake"])
    data = json.loads(curate_images.CATALOG.read_text(encoding="utf-8"))
    ids = [entry["id"] for entry in data["entries"]]
    assert ids == sorted(ids)
