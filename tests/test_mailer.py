"""Message assembly: MIME structure, inline image, Bcc (specs/004)."""

from pathlib import Path

import pytest

import mailer
from config import AppConfig

REPO_ROOT = Path(__file__).resolve().parent.parent
IMAGE = REPO_ROOT / "images" / "small_bday1.png"
HTML_BODY = ('<html><body><p>Hallo</p>'
             f'<p><img src="cid:{mailer.IMAGE_CID}"></p></body></html>')


def make_config(bcc_addr: str | None = None) -> AppConfig:
    return AppConfig(mailhost="mail.example.org", port=587, login="login",
                     password="password", from_addr="from@example.org",
                     sender="Chris", bcc_addr=bcc_addr)


def build(bcc_addr: str | None = None, image_path: Path = IMAGE):
    return mailer.build_message(make_config(bcc_addr), "owner@example.org",
                                "Betreff", HTML_BODY, image_path)


def test_mime_tree_matches_contract():
    message = build()
    types = [part.get_content_type() for part in message.walk()]
    assert types == ["multipart/alternative", "multipart/related",
                     "text/html", "image/png"]


def test_inline_image_is_referenced_and_complete():
    message = build()
    image_part = list(message.walk())[-1]
    assert image_part["Content-ID"] == f"<{mailer.IMAGE_CID}>"
    assert image_part.get_content() == IMAGE.read_bytes()
    html_part = message.get_body(preferencelist=("html",))
    assert f"cid:{mailer.IMAGE_CID}" in html_part.get_content()


def test_html_body_is_unchanged():
    html_part = build().get_body(preferencelist=("html",))
    assert html_part.get_content().strip() == HTML_BODY


def test_headers_come_from_arguments():
    message = build()
    assert message["From"] == "from@example.org"
    assert message["To"] == "owner@example.org"
    assert message["Subject"] == "Betreff"


def test_bcc_only_when_configured():
    assert build(bcc_addr="bcc@example.org")["Bcc"] == "bcc@example.org"
    assert build(bcc_addr=None)["Bcc"] is None


# --- image type comes from the file (specs/004 research R5) --------------

def test_png_image_is_declared_png():
    image_part = list(build().walk())[-1]
    assert image_part.get_content_type() == "image/png"


def test_jpeg_image_is_declared_jpeg(tmp_path):
    jpeg = tmp_path / "x.jpg"
    jpeg.write_bytes(b"\xff\xd8\xff fake jpeg")
    image_part = list(build(image_path=jpeg).walk())[-1]
    assert image_part.get_content_type() == "image/jpeg"


def test_non_image_file_is_rejected(tmp_path):
    text_file = tmp_path / "x.txt"
    text_file.write_text("not an image")
    with pytest.raises(ValueError):
        build(image_path=text_file)


# --- mail size (specs/005 SC-007, FR-006) ---------------------------------

def test_largest_allowed_image_keeps_mail_under_one_megabyte(tmp_path):
    image = tmp_path / "big.jpg"
    image.write_bytes(b"\xff\xd8\xff" + b"x" * (500 * 1024 - 3))
    message = build(image_path=image)
    assert len(bytes(message)) < 1024 * 1024
