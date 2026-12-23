"""Tab import (SPEC 20): reading, matching and attaching tab files."""

import io
import struct
import zipfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Attachment, Item
from app.tabs import Guess, find_tab_url, match_song, read_guess


def _gp5(title: str, artist: str) -> bytes:
    version = b"FICHIER GUITAR PRO v5.10"
    out = bytes([len(version)]) + version.ljust(30, b"\0")
    for s in (title, "", artist):
        raw = s.encode("cp1252")
        out += struct.pack("<i", len(raw) + 1) + bytes([len(raw)]) + raw
    return out + b"\0" * 50


def _gp(title: str, artist: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(
            "Content/score.gpif",
            f"<GPIF><Score><Title><![CDATA[{title}]]></Title><Artist>{artist}</Artist></Score></GPIF>",
        )
    return buf.getvalue()


SONGS = [
    Item(id=1, kind="song", title="Black Dog", artist="Led Zeppelin"),
    Item(id=2, kind="song", title="Bron-Yr-Aur", artist="Led Zeppelin"),
    Item(id=3, kind="song", title="Hurt", artist="Johnny Cash"),
    Item(id=4, kind="song", title="Hurt", artist="Nine Inch Nails"),
    Item(id=5, kind="exercise", title="Spider", artist=None),
    Item(id=6, kind="song", title="Kashmir (Rough Mix)", artist="Led Zeppelin"),
    Item(id=7, kind="song", title="Kashmir", artist="Led Zeppelin"),
]


@pytest.mark.parametrize(
    ("filename", "song"),
    [
        ("Led Zeppelin - Black Dog.gp5", 1),
        ("Black Dog - Led Zeppelin (ver 3 by someone).gp4", 1),
        ("led_zeppelin-black_dog.gp3", 1),
        ("Led Zeppelin Black Dog.pdf", 1),
        ("04 - Black Dog.gp", 1),
        ("BLACK DOG tab.gpx", 1),
        ("Bron-Yr-Aur.gp5", 2),
        ("Led Zeppelin - Bron-Yr-Aur.gp5", 2),
        ("Johnny Cash - Hurt.gp5", 3),
        ("Hurt.gp5", None),  # two artists
        ("Kashmir.gp5", 7),  # the song itself, not the rough mix
        ("Rush - Black Dog.gp5", None),
        ("Spider.gp5", None),  # an exercise
        (".gp5", None),
    ],
)
def test_match_by_name(filename: str, song: int | None) -> None:
    hit = match_song(filename, None, SONGS)
    assert (hit.id if hit else None) == song


def test_title_inside_the_file_wins_over_its_name() -> None:
    for name, data in (
        ("x1.gp5", _gp5("Black Dog", "Led Zeppelin")),
        ("x1.gp", _gp("Black Dog", "Led Zeppelin")),
    ):
        file = io.BytesIO(data)
        inside = read_guess(name, file)
        assert inside == Guess("Black Dog", "Led Zeppelin")
        assert file.tell() == 0
        hit = match_song(name, inside, SONGS)
        assert hit is not None and hit.id == 1


@pytest.mark.parametrize("name", ["a.gp", "a.gp5", "a.gpx", "a.pdf"])
@pytest.mark.parametrize("data", [b"", b"junk" * 40, _gp5("Song", "")[:36]])
def test_unreadable_files_give_no_guess(name: str, data: bytes) -> None:
    assert read_guess(name, io.BytesIO(data)) is None


def test_import_attaches_and_reports(client: TestClient, db: Session, settings) -> None:
    item = Item(kind="song", title="Black Dog", artist="Led Zeppelin", status="learning", notes="")
    db.add(item)
    db.commit()
    assert "Songs without a tab (1 of 1)" in client.get("/tabs").text

    data = _gp5("Black Dog", "Led Zeppelin")
    files = [
        ("files", ("dog.gp5", data, "application/octet-stream")),
        ("files", ("Unknown.gp5", b"junk", "application/octet-stream")),
        ("files", ("song.mp3", b"junk", "audio/mpeg")),
    ]
    body = client.post("/tabs/import", files=files).text
    assert "Added to Black Dog" in body and "No matching song" in body
    assert "Not a tab file" in body and "Every song has a tab." in body
    att = db.scalars(select(Attachment)).one()
    assert (att.item_id, att.kind, att.filename) == (item.id, "tab", "dog.gp5")
    stored = settings.MEDIA_DIR / "attachments"
    assert (stored / att.stored_name).read_bytes() == data

    # The same file again changes nothing, on disk either.
    assert "Already on Black Dog" in client.post("/tabs/import", files=files[:1]).text
    db.expire_all()
    assert len(db.scalars(select(Attachment)).all()) == 1
    assert len(list(stored.iterdir())) == 1

    page = client.get(f"/items/{item.id}").text
    assert "dog.gp5" in page and "Find a tab" not in page


def test_item_page_links_to_a_tab_search(client: TestClient, db: Session) -> None:
    item = Item(
        kind="song", title="Rock & Roll", artist="Led Zeppelin", status="learning", notes=""
    )
    db.add(item)
    db.commit()
    url = find_tab_url("Rock & Roll", "Led Zeppelin")
    assert url == "https://www.songsterr.com/?pattern=Led+Zeppelin+Rock+%26+Roll"
    assert f'href="{url}"' in client.get(f"/items/{item.id}").text
