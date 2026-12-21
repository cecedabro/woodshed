"""Tests for compare (SPEC 8.4)."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Item, Take


def _item(db: Session, title: str) -> Item:
    i = Item(kind="song", title=title, status="learning", notes="")
    db.add(i)
    db.commit()
    db.refresh(i)
    return i


def _take(db: Session, item: Item, when: datetime, bpm: int, note: str = "") -> Take:
    t = Take(
        item_id=item.id,
        stored_name="x.webm",
        content_type="audio/webm",
        size_bytes=1,
        duration_seconds=30,
        bpm=bpm,
        note=note,
        recorded_at=when,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@pytest.fixture()
def pair(db: Session) -> tuple[Item, Take, Take]:
    item = _item(db, "Red House")
    old = _take(db, item, datetime(2026, 11, 3, 18, 5, tzinfo=UTC), 90, note="first try")
    new = _take(db, item, datetime(2026, 11, 10, 18, 5, tzinfo=UTC), 104)
    return item, old, new


@pytest.mark.parametrize("swap", [False, True])
def test_older_take_is_on_the_left_either_way(
    client: TestClient, pair: tuple[Item, Take, Take], swap: bool
) -> None:
    item, old, new = pair
    a, b = (new, old) if swap else (old, new)
    r = client.get(f"/items/{item.id}/compare?a={a.id}&b={b.id}")
    assert r.status_code == 200
    html = r.text
    assert html.index(f"/media/take/{old.id}") < html.index(f"/media/take/{new.id}")
    assert html.index("90 BPM") < html.index("104 BPM")
    assert "Tue 3 Nov, 19:05" in html and "Tue 10 Nov, 19:05" in html
    assert "first try" in html
    assert html.count("<audio") == 2


def test_take_of_another_item_is_404(client: TestClient, db: Session, pair) -> None:
    item, old, _ = pair
    other = _item(db, "Other")
    foreign = _take(db, other, datetime(2026, 11, 11, 18, 5, tzinfo=UTC), 80)
    assert client.get(f"/items/{item.id}/compare?a={old.id}&b={foreign.id}").status_code == 404
    assert client.get(f"/items/{item.id}/compare?a={foreign.id}&b={old.id}").status_code == 404


def test_unknown_take_or_item_is_404(client: TestClient, pair) -> None:
    item, old, _ = pair
    assert client.get(f"/items/{item.id}/compare?a={old.id}&b=9999").status_code == 404
    assert client.get(f"/items/9999/compare?a={old.id}&b={old.id}").status_code == 404


def test_missing_params_is_422(client: TestClient, pair) -> None:
    item, old, _ = pair
    assert client.get(f"/items/{item.id}/compare?a={old.id}").status_code == 422
