"""Scales, jam, listen, by-ear pages and song links (SPEC 15–18)."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Attachment, Item, Setting


def _selected(html: str, select_id: str) -> str | None:
    block = re.search(rf'<select[^>]*id="{select_id}"[^>]*>(.*?)</select>', html, re.S)
    assert block, select_id
    match = re.search(r'<option value="([^"]*)" selected>', block.group(1))
    return match.group(1) if match else None


def _options(html: str, select_id: str) -> list[str]:
    block = re.search(rf'<select[^>]*id="{select_id}"[^>]*>(.*?)</select>', html, re.S)
    assert block, select_id
    return re.findall(r'<option value="([^"]*)"', block.group(1))


def _notes(html: str) -> str:
    match = re.search(r'<p id="scale-notes"[^>]*>([^<]*)</p>', html)
    assert match
    return match.group(1)


# ---------------------------------------------------------------- /scales


def test_scales_defaults(client: TestClient) -> None:
    resp = client.get("/scales")
    assert resp.status_code == 200
    assert _selected(resp.text, "scale-root") == "A"
    assert _selected(resp.text, "scale-id") == "minor_pentatonic"
    assert _notes(resp.text) == "A C D E G"
    assert len(_options(resp.text, "scale-root")) == 12
    assert len(_options(resp.text, "scale-id")) == 10
    assert 'id="fretboard"' in resp.text
    assert 'data-root="A"' in resp.text
    assert 'src="/static/js/scales-page.js"' in resp.text
    assert 'name="labels" value="note" checked' in resp.text


def test_scales_from_query_and_fallback(client: TestClient) -> None:
    resp = client.get("/scales?root=E&scale=blues")
    assert _selected(resp.text, "scale-root") == "E"
    assert _selected(resp.text, "scale-id") == "blues"
    assert _notes(resp.text) == "E G A A# B D"
    resp = client.get("/scales?root=zzz&scale=nope")
    assert _selected(resp.text, "scale-root") == "A"
    assert _selected(resp.text, "scale-id") == "minor_pentatonic"


def test_scales_links_to_jam_and_listen(client: TestClient) -> None:
    html = client.get("/scales?root=C%23&scale=dorian").text
    assert 'href="/jam"' in html
    assert 'href="/listen?root=C%23&amp;scale=dorian"' in html


# ---------------------------------------------------------------- /jam


def test_jam_page(client: TestClient) -> None:
    resp = client.get("/jam")
    assert resp.status_code == 200
    html = resp.text
    assert len(_options(html, "jam-key")) == 12
    assert _options(html, "jam-progression") == [
        "blues12",
        "minor_blues",
        "minor_vamp",
        "rock_145",
        "minor_rock",
        "mixo_vamp",
        "one_chord",
    ]
    assert 'name="style" value="shuffle" checked' in html
    assert 'name="style" value="rock"' in html
    for el_id in (
        "jam-bpm",
        "jam-volume",
        "jam-start",
        "jam-chord",
        "jam-next",
        "jam-bar",
        "jam-scale",
        "jam-link-scales",
        "jam-link-listen",
    ):
        assert f'id="{el_id}"' in html, el_id
    assert html.count("data-bpm=") == 4
    assert 'src="/static/js/jam-page.js"' in html


# ---------------------------------------------------------------- /listen


def test_listen_page(client: TestClient) -> None:
    resp = client.get("/listen")
    assert resp.status_code == 200
    html = resp.text
    for el_id in (
        "listen-device",
        "listen-toggle",
        "listen-note",
        "listen-status",
        "listen-root",
        "listen-scale",
        "fretboard",
        "listen-score",
        "listen-reset",
    ):
        assert f'id="{el_id}"' in html, el_id
    assert _options(html, "listen-device") == [""]
    assert _selected(html, "listen-root") == "A"
    assert _selected(html, "listen-scale") == "minor_pentatonic"
    assert 'data-a4="440"' in html
    assert "In scale: 0 of 0 (0 %)" in html
    assert 'href="/jam"' in html
    assert 'src="/static/js/listen-page.js"' in html


def test_listen_query_and_a4(client: TestClient, db: Session) -> None:
    db.add(Setting(key="tuner_a4", value="432"))
    db.commit()
    html = client.get("/listen?root=E&scale=blues").text
    assert _selected(html, "listen-root") == "E"
    assert _selected(html, "listen-scale") == "blues"
    assert 'data-a4="432"' in html


# ---------------------------------------------------------------- by ear


def _item(db: Session, url: str | None = None) -> Item:
    item = Item(kind="song", title="Red House", status="learning", notes="", original_url=url)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def _attachment(db: Session, item: Item, kind: str) -> Attachment:
    att = Attachment(
        item_id=item.id,
        kind=kind,
        label="",
        filename=f"f.{kind}",
        stored_name=f"f.{kind}",
        content_type="audio/mpeg" if kind == "audio" else "application/octet-stream",
        size_bytes=3,
    )
    db.add(att)
    db.commit()
    db.refresh(att)
    return att


def test_ear_page(client: TestClient, db: Session) -> None:
    item = _item(db)
    audio = _attachment(db, item, "audio")
    resp = client.get(f"/items/{item.id}/ear/{audio.id}")
    assert resp.status_code == 200
    html = resp.text
    assert f'src="/media/attachment/{audio.id}"' in html
    assert f'data-attachment-id="{audio.id}"' in html
    for el_id in ("ear-audio", "ear-set-a", "ear-set-b", "ear-clear", "ear-loop", "ear-marker"):
        assert f'id="{el_id}"' in html, el_id
    assert 'id="ear-markers"' in html
    assert html.count('name="rate"') == 6
    assert 'value="1" checked' in html
    assert "50\u00a0%" in html and "100\u00a0%" in html
    assert f'href="/items/{item.id}"' in html


def test_ear_page_404s(client: TestClient, db: Session) -> None:
    item = _item(db)
    other = _item(db)
    tab = _attachment(db, item, "tab")
    other_audio = _attachment(db, other, "audio")
    assert client.get(f"/items/{item.id}/ear/{tab.id}").status_code == 404
    assert client.get(f"/items/{item.id}/ear/{other_audio.id}").status_code == 404
    assert client.get(f"/items/{item.id}/ear/999999").status_code == 404
    assert client.get(f"/items/999999/ear/{other_audio.id}").status_code == 404


def test_item_page_links_audio_to_ear_page(client: TestClient, db: Session) -> None:
    item = _item(db)
    audio = _attachment(db, item, "audio")
    tab = _attachment(db, item, "tab")
    html = client.get(f"/items/{item.id}").text
    assert f'href="/items/{item.id}/ear/{audio.id}"' in html
    assert f"/ear/{tab.id}" not in html


# ---------------------------------------------------------------- song links


@pytest.mark.parametrize(
    ("url", "service"),
    [
        ("https://open.spotify.com/track/abc", "Spotify"),
        ("https://www.youtube.com/watch?v=1", "YouTube"),
    ],
)
def test_item_page_open_in_service(client: TestClient, db: Session, url: str, service: str) -> None:
    item = _item(db, url)
    html = client.get(f"/items/{item.id}").text
    pattern = rf'<a [^>]*href="{re.escape(url)}"[^>]*>(?:(?!</a>).)*Open in {service}'
    match = re.search(pattern, html, re.S)
    assert match, html
    assert 'target="_blank"' in match.group(0)
    assert 'rel="noopener"' in match.group(0)


def test_item_page_unknown_link_shows_host(client: TestClient, db: Session) -> None:
    item = _item(db, "https://example.com/x")
    html = client.get(f"/items/{item.id}").text
    assert "Open in" not in html
    assert "example.com" in html


def test_item_page_without_link(client: TestClient, db: Session) -> None:
    item = _item(db)
    html = client.get(f"/items/{item.id}").text
    assert "Open in" not in html
    assert ">Original<" not in html


def test_new_item_form_hint(client: TestClient) -> None:
    assert "Paste a Spotify, YouTube or other link" in client.get("/items/new").text


# ---------------------------------------------------------------- README


def test_readme_lists_the_tools() -> None:
    readme = (Path(__file__).resolve().parents[2] / "README.md").read_text()
    for path in ("/tuner", "/metronome", "/scales", "/jam", "/listen", "/ear/"):
        assert path in readme, path


def test_destructive_buttons_ask_first(client: TestClient, db: Session) -> None:
    item = _item(db)
    _attachment(db, item, "audio")
    html = client.get(f"/items/{item.id}").text
    assert 'data-confirm="Remove this file?' in html
    take_row = (
        Path(__file__).resolve().parents[1] / "app" / "templates" / "partials" / "take_row.html"
    ).read_text()
    assert "hx-confirm=" in take_row
    app_js = (Path(__file__).resolve().parents[1] / "app" / "static" / "js" / "app.js").read_text()
    assert "data-confirm" in app_js or "dataset.confirm" in app_js


# ---------------------------------------------------------------- walkthrough fixes


def test_item_page_shows_year(client: TestClient, db: Session) -> None:
    item = Item(kind="song", title="Pride and Joy", status="learning", notes="", year=1983)
    db.add(item)
    db.commit()
    html = client.get(f"/items/{item.id}").text
    assert re.search(r'row-title">Year</span>.*?row-value">1983<', html, re.S)
    plain = _item(db)
    assert "row-title\">Year<" not in client.get(f"/items/{plain.id}").text


def test_progress_chart_marks_alternate_week_labels(client: TestClient) -> None:
    html = client.get("/progress").text
    weeks = re.findall(r'<text class="chart-label chart-week([^"]*)"', html)
    assert len(weeks) == 12
    assert weeks[-1] == "", "this week's label always shows"
    assert sum(1 for w in weeks if "chart-week-alt" in w) == 6
