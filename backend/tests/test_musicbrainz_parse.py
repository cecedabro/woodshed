"""Tests for the pure part of app/musicbrainz.py (T74).

Covers Candidate, build_query, and parse_recordings using the real
MusicBrainz fixtures shipped with the project.
"""

import json
from pathlib import Path

from app.musicbrainz import Candidate, build_query, parse_recordings

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_bytes().decode())


# ---------------------------------------------------------------------------
# Texas Flood fixture – one candidate after dedupe
# ---------------------------------------------------------------------------


def test_texas_flood_one_candidate_after_dedupe() -> None:
    """Texas Flood + Stevie Ray Vaughan yields exactly one candidate."""
    data = _load("mb_recording_search.json")
    results = parse_recordings(data)
    srv = [c for c in results if c.artist == "Stevie Ray Vaughan"]
    assert len(srv) == 1


def test_texas_flood_candidate_has_earliest_year() -> None:
    """The surviving candidate carries the earliest first-release-date."""
    data = _load("mb_recording_search.json")
    results = parse_recordings(data)
    srv = [c for c in results if c.artist == "Stevie Ray Vaughan"]
    assert len(srv) == 1
    assert srv[0].date == "1990"


def test_texas_flood_candidate_length_mss() -> None:
    """The surviving candidate has a m:ss length (from earliest-year recording)."""
    data = _load("mb_recording_search.json")
    results = parse_recordings(data)
    srv = [c for c in results if c.artist == "Stevie Ray Vaughan"]
    assert len(srv) == 1
    assert srv[0].length == "5:44"


def test_texas_flood_candidate_title() -> None:
    """Deduped candidate preserves the title."""
    data = _load("mb_recording_search.json")
    results = parse_recordings(data)
    srv = [c for c in results if c.artist == "Stevie Ray Vaughan"]
    assert srv[0].title == "Texas Flood"


# ---------------------------------------------------------------------------
# Blackbird fixture – at most 8, all titled Blackbird, sorted by score/date
# ---------------------------------------------------------------------------


def test_blackbird_at_most_8_candidates() -> None:
    """Blackbird search returns at most 8 candidates."""
    data = _load("mb_search_blackbird.json")
    results = parse_recordings(data)
    assert len(results) <= 8


def test_blackbird_all_titled_blackbird() -> None:
    """Every candidate from the Blackbird fixture is titled 'Blackbird'."""
    data = _load("mb_search_blackbird.json")
    results = parse_recordings(data)
    for c in results:
        assert c.title == "Blackbird"


def test_blackbird_sorted_by_score_then_date() -> None:
    """Candidates are sorted by score descending, then date ascending."""
    data = _load("mb_search_blackbird.json")
    results = parse_recordings(data)
    for i in range(len(results) - 1):
        a, b = results[i], results[i + 1]
        if a.score > b.score:
            continue
        elif a.score == b.score:
            assert a.date <= b.date, (
                f"scores equal but dates not ascending: {a.date!r} vs {b.date!r}"
            )
        else:
            raise AssertionError(f"scores out of order: {a.score} < {b.score}")


# ---------------------------------------------------------------------------
# build_query – quoting and escaping
# ---------------------------------------------------------------------------


def test_build_query_escapes_quotes_in_title() -> None:
    'build_query("Say \\"Hi\\"", None) escapes the double quotes.'
    q = build_query('Say "Hi"', None)
    assert q == r'recording:"Say \"Hi\""'


def test_build_query_includes_artist_clause() -> None:
    """With an artist the query contains  AND artist:"…"."""
    q = build_query("Texas Flood", "Stevie Ray Vaughan")
    assert ' AND artist:"Stevie Ray Vaughan"' in q


def test_build_query_no_artist_clause_when_none() -> None:
    """When artist is None there is no artist clause."""
    q = build_query("Texas Flood", None)
    assert "AND" not in q
    assert q == 'recording:"Texas Flood"'


def test_build_query_escapes_backslashes() -> None:
    """Backslashes in title are escaped."""
    q = build_query("C:\\Path", "Artist")
    assert r"C:\\Path" in q


# ---------------------------------------------------------------------------
# Candidate dataclass basics
# ---------------------------------------------------------------------------


def test_candidate_is_frozen() -> None:
    """Candidate is an immutable dataclass."""
    c = Candidate(
        mbid="abc",
        title="T",
        artist="A",
        year=2000,
        length="3:12",
        release_group_id="rg",
        score=90,
        date="2000",
    )
    try:
        c.title = "X"
    except AttributeError:
        pass
    else:
        raise AssertionError("Candidate should be immutable")


# ---------------------------------------------------------------------------
# Studio album pick (for Lidarr requests)
# ---------------------------------------------------------------------------


def test_parse_keeps_the_artist_id() -> None:
    data = {
        "recordings": [
            {
                "id": "r1",
                "title": "Black Dog",
                "artist-credit": [{"name": "Led Zeppelin", "artist": {"id": "lz"}}],
                "first-release-date": "1971-11-08",
                "score": 100,
            }
        ]
    }
    (c,) = parse_recordings(data)
    assert c.artist_id == "lz"


def _albums_fetch(groups: list[dict], tracks: dict[str, list[str]], urls: list[str]):
    def fetch(url: str, ua: str, timeout: float) -> bytes:
        urls.append(url)
        if "/release-group?" in url:
            return json.dumps({"release-groups": groups}).encode()
        rg = url.rsplit("release-group=", 1)[1]
        media = [{"tracks": [{"title": t} for t in tracks.get(rg, [])]}]
        return json.dumps({"releases": [{"media": media}]}).encode()

    return fetch


def _group(rgid: str, date: str, secondary: list[str] | None = None) -> dict:
    return {"id": rgid, "first-release-date": date, "secondary-types": secondary or []}


def test_album_with_track_walks_studio_albums_in_release_order() -> None:
    from app.musicbrainz import RateLimiter, album_with_track

    groups = [
        _group("rg-best-of", "1990", ["Compilation"]),
        _group("rg-iv", "1971-11-08"),
        _group("rg-live", "1976", ["Live"]),
        _group("rg-ii", "1969-10-22"),
        _group("rg-remaster", "2014"),
    ]
    tracks = {
        "rg-ii": ["Whole Lotta Love"],
        "rg-iv": ["Black Dog", "Rock and Roll"],
        "rg-remaster": ["Black Dog (Remaster)"],
        "rg-best-of": ["Black Dog"],
    }
    urls: list[str] = []
    limiter = RateLimiter(clock=lambda: 0.0, sleep=lambda _s: None)
    fetch = _albums_fetch(groups, tracks, urls)
    assert album_with_track("Black Dog", "lz", limiter=limiter, _fetch=fetch) == "rg-iv"
    assert "artist=lz" in urls[0] and "type=album" in urls[0]
    assert [u.rsplit("=", 1)[1] for u in urls[1:]] == ["rg-ii", "rg-iv"]  # stops when found

    urls.clear()
    assert album_with_track("Stairway", "lz", limiter=limiter, _fetch=fetch, max_albums=2) is None
    assert len(urls) == 3  # the album list plus at most two track lists


def test_album_with_track_raises_when_musicbrainz_is_down() -> None:
    from urllib.error import HTTPError

    from app.musicbrainz import MBUnavailable, RateLimiter, album_with_track

    def fetch(url: str, ua: str, timeout: float) -> bytes:
        raise HTTPError(url, 503, "down", {}, None)  # type: ignore[arg-type]

    limiter = RateLimiter(clock=lambda: 0.0, sleep=lambda _s: None)
    try:
        album_with_track("Black Dog", "lz", limiter=limiter, _fetch=fetch)
    except MBUnavailable:
        pass
    else:
        raise AssertionError("expected MBUnavailable")


def test_album_with_track_retries_a_503() -> None:
    from urllib.error import HTTPError

    from app.musicbrainz import RateLimiter, album_with_track

    inner = _albums_fetch([_group("rg-iv", "1971")], {"rg-iv": ["Black Dog"]}, [])
    calls = {"n": 0}

    def flaky(url: str, ua: str, timeout: float) -> bytes:
        calls["n"] += 1
        if calls["n"] == 1:
            raise HTTPError(url, 503, "slow down", {}, None)  # type: ignore[arg-type]
        return inner(url, ua, timeout)

    sleeps: list[float] = []
    limiter = RateLimiter(clock=lambda: 0.0, sleep=sleeps.append)
    assert album_with_track("Black Dog", "lz", limiter=limiter, _fetch=flaky) == "rg-iv"
    assert 2.0 in sleeps
