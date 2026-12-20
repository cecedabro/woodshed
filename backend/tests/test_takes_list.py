"""Tests for the takes list on the item page (SPEC 8.3)."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Item, Take


@pytest.fixture()
def item(db: Session) -> Item:
    i = Item(kind="song", title="Red House", status="learning", notes="")
    db.add(i)
    db.commit()
    db.refresh(i)
    return i


def _take(db: Session, item: Item, when: datetime, **kw: object) -> Take:
    t = Take(
        item_id=item.id,
        stored_name=str(kw.pop("stored_name", "x.webm")),
        content_type="audio/webm",
        size_bytes=10,
        duration_seconds=int(kw.pop("duration_seconds", 65)),  # type: ignore[call-overload]
        recorded_at=when,
        **kw,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


def test_takes_listed_newest_first_with_details(
    client: TestClient, db: Session, item: Item
) -> None:
    old = _take(db, item, datetime(2026, 11, 3, 18, 5, tzinfo=UTC), bpm=90, duration_seconds=65)
    new = _take(db, item, datetime(2026, 11, 10, 18, 5, tzinfo=UTC), bpm=104, duration_seconds=7)
    html = client.get(f"/items/{item.id}").text
    assert html.index(f'id="take-{new.id}"') < html.index(f'id="take-{old.id}"')
    assert "Tue 3 Nov, 19:05" in html  # 18:05 UTC is 19:05 in Amsterdam
    assert "1:05" in html and "0:07" in html
    assert "90 BPM" in html and "104 BPM" in html
    assert f'<source src="/media/take/{new.id}" type="audio/webm">' in html
    assert 'controls preload="none"' in html
    assert "Record a take" in html
    assert f'hx-post="/items/{item.id}/takes/{new.id}/_delete"' in html
    assert f'action="/items/{item.id}/takes/{new.id}/note"' in html


def test_no_takes_shows_empty_state_and_no_compare(client: TestClient, item: Item) -> None:
    html = client.get(f"/items/{item.id}").text
    assert "No takes recorded yet" in html
    assert "/compare" not in html


def test_compare_form_lists_both_takes(client: TestClient, db: Session, item: Item) -> None:
    a = _take(db, item, datetime(2026, 11, 3, 18, 5, tzinfo=UTC))
    b = _take(db, item, datetime(2026, 11, 10, 18, 5, tzinfo=UTC))
    html = client.get(f"/items/{item.id}").text
    assert f'action="/items/{item.id}/compare"' in html
    assert 'name="a"' in html and 'name="b"' in html
    assert f'value="{a.id}"' in html and f'value="{b.id}"' in html


def test_save_note_htmx_returns_row_and_persists(
    client: TestClient, db: Session, item: Item
) -> None:
    t = _take(db, item, datetime(2026, 11, 3, 18, 5, tzinfo=UTC))
    r = client.post(
        f"/items/{item.id}/takes/{t.id}/note",
        data={"note": "  too\nrushed <b> "},
        headers={"HX-Request": "true"},
    )
    assert r.status_code == 200
    assert f'id="take-{t.id}"' in r.text
    assert 'value="too rushed &lt;b&gt;"' in r.text
    db.expire_all()
    assert db.get(Take, t.id).note == "too rushed <b>"  # type: ignore[union-attr]


def test_note_is_capped_at_200_chars(client: TestClient, db: Session, item: Item) -> None:
    t = _take(db, item, datetime(2026, 11, 3, 18, 5, tzinfo=UTC))
    client.post(f"/items/{item.id}/takes/{t.id}/note", data={"note": "x" * 500})
    db.expire_all()
    assert len(db.get(Take, t.id).note) == 200  # type: ignore[union-attr]


def test_note_without_htmx_redirects(client: TestClient, db: Session, item: Item) -> None:
    t = _take(db, item, datetime(2026, 11, 3, 18, 5, tzinfo=UTC))
    r = client.post(
        f"/items/{item.id}/takes/{t.id}/note", data={"note": "ok"}, follow_redirects=False
    )
    assert r.status_code == 303
    assert r.headers["location"] == f"/items/{item.id}"


def test_delete_removes_row_and_file(
    client: TestClient, db: Session, item: Item, settings: Settings
) -> None:
    folder: Path = settings.MEDIA_DIR / "takes"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "gone.webm").write_bytes(b"abc")
    t = _take(db, item, datetime(2026, 11, 3, 18, 5, tzinfo=UTC), stored_name="gone.webm")
    r = client.post(f"/items/{item.id}/takes/{t.id}/_delete", headers={"HX-Request": "true"})
    assert r.status_code == 200 and r.text == ""
    assert not (folder / "gone.webm").exists()
    db.expire_all()
    assert db.scalars(select(Take)).all() == []


def test_delete_with_missing_file_still_works(client: TestClient, db: Session, item: Item) -> None:
    t = _take(db, item, datetime(2026, 11, 3, 18, 5, tzinfo=UTC), stored_name="never.webm")
    r = client.post(f"/items/{item.id}/takes/{t.id}/_delete", follow_redirects=False)
    assert r.status_code == 303


def test_take_of_other_item_is_404(client: TestClient, db: Session, item: Item) -> None:
    other = Item(kind="song", title="Other", status="learning", notes="")
    db.add(other)
    db.commit()
    t = _take(db, other, datetime(2026, 11, 3, 18, 5, tzinfo=UTC))
    assert client.post(f"/items/{item.id}/takes/{t.id}/note", data={"note": "x"}).status_code == 404
    assert client.post(f"/items/{item.id}/takes/{t.id}/_delete").status_code == 404
    assert db.get(Take, t.id) is not None


def test_requires_login(anon_client: TestClient) -> None:
    r = anon_client.post("/items/1/takes/1/_delete", follow_redirects=False)
    assert r.status_code in (303, 401)
