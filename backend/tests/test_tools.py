"""Shared Tools data and nav (SPEC 15.1, 15.2; docs/backend.md §tools)."""

from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient

from app.tools import ROOTS, SCALES, TOOLS, parse_scale_params

SCALE_IDS = [
    "major",
    "minor",
    "major_pentatonic",
    "minor_pentatonic",
    "blues",
    "dorian",
    "mixolydian",
    "phrygian",
    "lydian",
    "harmonic_minor",
]


class _ToolsNav(HTMLParser):
    """Collects (href, text, aria-current) of the links inside `.tools-nav`."""

    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.links: list[tuple[str, str, str | None]] = []
        self._open: tuple[str, str | None] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "div" and "tools-nav" in (a.get("class") or "").split():
            self.depth = 1
        elif self.depth and tag == "div":
            self.depth += 1
        elif self.depth and tag == "a":
            self._open = (a.get("href") or "", a.get("aria-current"))

    def handle_endtag(self, tag: str) -> None:
        if self.depth and tag == "div":
            self.depth -= 1

    def handle_data(self, data: str) -> None:
        if self._open is not None and data.strip():
            href, current = self._open
            self.links.append((href, data.strip(), current))
            self._open = None


def nav_links(html: str) -> list[tuple[str, str, str | None]]:
    parser = _ToolsNav()
    parser.feed(html)
    return parser.links


def test_roots_are_the_twelve_sharp_names() -> None:
    assert ROOTS == ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def test_scale_ids_match_theory_js() -> None:
    assert [scale_id for scale_id, _ in SCALES] == SCALE_IDS


def test_parse_scale_params_keeps_a_valid_pair() -> None:
    assert parse_scale_params("E", "blues") == ("E", "blues")
    assert parse_scale_params("C#", "dorian") == ("C#", "dorian")


@pytest.mark.parametrize(
    ("root", "scale", "expected"),
    [
        ("H", "blues", ("A", "blues")),
        ("E", "nope", ("E", "minor_pentatonic")),
        (None, None, ("A", "minor_pentatonic")),
        ("a", "Blues", ("A", "minor_pentatonic")),
        ("", "", ("A", "minor_pentatonic")),
    ],
)
def test_parse_scale_params_falls_back(
    root: str | None, scale: str | None, expected: tuple[str, str]
) -> None:
    assert parse_scale_params(root, scale) == expected


@pytest.mark.parametrize(("path", "label"), [("/tuner", "Tuner"), ("/metronome", "Metronome")])
def test_tool_page_shows_every_tool_and_marks_itself(
    client: TestClient, path: str, label: str
) -> None:
    resp = client.get(path)
    assert resp.status_code == 200
    links = nav_links(resp.text)
    assert [(href, text) for href, text, _ in links] == TOOLS
    assert [text for _, text, current in links if current == "true"] == [label]
