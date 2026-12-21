"""Accessibility pass over every page (SPEC 10.2, 10.5).

Renders each page logged in with seed rows and checks the markup with ``html.parser``:
one <h1>, labelled form controls, named buttons, <html lang="en">, no inline script
code and no on*= handlers.
"""

from datetime import UTC, datetime
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Attachment, Item, Routine, RoutineBlock, Take


class Audit(HTMLParser):
    """Collects the facts the checks need from one HTML document."""

    def __init__(self) -> None:
        super().__init__()
        self.h1 = 0
        self.html_lang: str | None = None
        self.label_for: set[str] = set()
        self.controls: list[dict[str, str | None]] = []
        self.control_in_label: list[bool] = []
        self.buttons: list[dict[str, str | None]] = []
        self.button_text: list[str] = []
        self.inline_scripts: list[str] = []
        self.handlers: list[str] = []
        self._label_depth = 0
        self._button: int | None = None
        self._script: int | None = None
        self._script_attrs: dict[str, str | None] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        for name in a:
            if name.startswith("on"):
                self.handlers.append(f"<{tag} {name}=>")
        if tag == "html":
            self.html_lang = a.get("lang")
        elif tag == "h1":
            self.h1 += 1
        elif tag == "label":
            self._label_depth += 1
            if a.get("for"):
                self.label_for.add(a["for"] or "")
        elif tag in ("input", "select", "textarea"):
            if tag == "input" and a.get("type") in ("hidden", "submit", "button", "image"):
                return
            self.controls.append(a)
            self.control_in_label.append(self._label_depth > 0)
        elif tag == "button":
            self.buttons.append(a)
            self.button_text.append("")
            self._button = len(self.buttons) - 1
        elif tag == "script":
            self._script = len(self.inline_scripts)
            self._script_attrs = a
            self.inline_scripts.append("")

    def handle_endtag(self, tag: str) -> None:
        if tag == "label":
            self._label_depth -= 1
        elif tag == "button":
            self._button = None
        elif tag == "script":
            self._script = None

    def handle_data(self, data: str) -> None:
        if self._button is not None:
            self.button_text[self._button] += data.strip()
        if self._script is not None:
            self.inline_scripts[self._script] += data.strip()


@pytest.fixture()
def seeded(db: Session) -> dict[str, int]:
    item = Item(kind="song", title="Red House", artist="Jimi", status="learning", notes="n")
    db.add(item)
    db.commit()
    db.add(
        Attachment(
            item_id=item.id,
            kind="audio",
            label="Backing",
            filename="b.mp3",
            stored_name="b.mp3",
            content_type="audio/mpeg",
            size_bytes=3,
        )
    )
    db.add(
        Attachment(
            item_id=item.id,
            kind="tab",
            label="Tab",
            filename="t.gp",
            stored_name="t.gp",
            content_type="application/octet-stream",
            size_bytes=3,
        )
    )
    for day in (3, 10):
        db.add(
            Take(
                item_id=item.id,
                stored_name="t.webm",
                content_type="audio/webm",
                size_bytes=1,
                duration_seconds=30,
                bpm=90,
                note="n",
                recorded_at=datetime(2026, 11, day, 18, 0, tzinfo=UTC),
            )
        )
    routine = Routine(name="Warm-up")
    db.add(routine)
    db.commit()
    db.add(RoutineBlock(routine_id=routine.id, position=1, item_id=item.id, minutes=5, bpm=80))
    db.commit()
    takes = [t.id for t in db.query(Take).order_by(Take.id)]
    tab = db.query(Attachment).filter_by(kind="tab").one()
    audio = db.query(Attachment).filter_by(kind="audio").one()
    return {
        "item": item.id,
        "routine": routine.id,
        "a": takes[0],
        "b": takes[1],
        "tab": tab.id,
        "audio": audio.id,
    }


def _pages(ids: dict[str, int]) -> list[str]:
    i, r = ids["item"], ids["routine"]
    return [
        "/",
        "/library",
        "/library?kind=song",
        "/items/new",
        f"/items/{i}",
        f"/items/{i}/edit",
        f"/items/{i}/delete",
        f"/items/{i}/tab/{ids['tab']}",
        f"/items/{i}/compare?a={ids['a']}&b={ids['b']}",
        "/routines",
        "/routines/new",
        f"/routines/{r}/edit",
        f"/routines/{r}/delete",
        f"/run/{r}",
        f"/run/item/{i}?minutes=10",
        "/metronome",
        "/tuner",
        "/scales",
        "/jam",
        "/listen",
        f"/items/{i}/ear/{ids['audio']}",
        "/progress",
        "/settings",
        "/styleguide",
        "/no-such-page",
    ]


def _audit(client: TestClient, path: str) -> Audit:
    resp = client.get(path)
    expected = 404 if path == "/no-such-page" else 200
    assert resp.status_code == expected, f"{path}: {resp.status_code}"
    audit = Audit()
    audit.feed(resp.text)
    return audit


def _check(audit: Audit, path: str) -> None:
    assert audit.h1 == 1, f"{path}: expected exactly one <h1>, found {audit.h1}"
    assert audit.html_lang == "en", f"{path}: <html lang> is {audit.html_lang!r}"
    assert not audit.handlers, f"{path}: inline handlers {audit.handlers}"
    code = [s for s in audit.inline_scripts if s]
    assert not code, f"{path}: inline script code {code[:1]}"
    for ctl, wrapped in zip(audit.controls, audit.control_in_label, strict=True):
        labelled = (
            (ctl.get("id") and ctl["id"] in audit.label_for) or ctl.get("aria-label") or wrapped
        )
        assert labelled, f"{path}: unlabelled control {ctl}"
    for btn, text in zip(audit.buttons, audit.button_text, strict=True):
        assert text or btn.get("aria-label"), f"{path}: button without name {btn}"


def test_every_page_passes(client: TestClient, seeded: dict[str, int]) -> None:
    controls = buttons = 0
    for path in _pages(seeded):
        audit = _audit(client, path)
        _check(audit, path)
        controls += len(audit.controls)
        buttons += len(audit.buttons)
    assert controls > 20 and buttons > 20  # the audit really saw the forms


def test_login_page_passes(anon_client: TestClient) -> None:
    _check(_audit(anon_client, "/login"), "/login")


def test_audit_catches_problems() -> None:
    """The checker itself must fail on bad markup, not pass trivially."""
    bad = Audit()
    bad.feed(
        '<html><body><h1>a</h1><h1>b</h1><input id="x"><button></button>'
        '<script>alert(1)</script><a onclick="x()">y</a></body></html>'
    )
    with pytest.raises(AssertionError):
        _check(bad, "bad")
    good = Audit()
    good.feed(
        '<html lang="en"><body><h1>a</h1><label for="x">X</label><input id="x">'
        '<label>Y <select name="y"></select></label><textarea aria-label="z"></textarea>'
        '<button aria-label="go"></button><button>Go</button>'
        '<script src="/a.js" type="module"></script></body></html>'
    )
    _check(good, "good")
    for fragment in ('<input id="x">', "<button></button>", "<h1>a</h1><h1>b</h1>"):
        one = Audit()
        one.feed(f'<html lang="en"><body><h1>t</h1>{fragment}</body></html>')
        with pytest.raises(AssertionError):
            _check(one, fragment)
