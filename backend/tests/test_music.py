"""Unit tests for app/music.py: Navidrome and Lidarr clients (SPEC 19), over a fake server."""

import hashlib
import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from app.config import Settings
from app.music import (
    Lidarr,
    MusicUnavailable,
    Navidrome,
    Track,
    _timeleft,
    clean_title,
    is_alternate,
    is_match,
    make_music,
    norm,
)

Handler = Callable[[httpx.Request], httpx.Response]


def _client(handler: Handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def _subsonic(body: dict[str, Any], status: str = "ok") -> httpx.Response:
    return httpx.Response(200, json={"subsonic-response": {"status": status, **body}})


SONGS = [
    {
        "id": "s1",
        "title": "Stairway to Heaven (Remaster)",
        "artist": "Led Zeppelin",
        "album": "Led Zeppelin IV",
        "year": 1971,
        "duration": 482,
    },
    {"id": "s2", "title": "Black Dog", "artist": "Led Zeppelin", "album": "IV", "duration": 296},
]


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Stairway to Heaven (Remaster)", "stairway to heaven"),
        ("Black Dog - Remastered 2012", "black dog"),
        ("Café del Mar", "cafe del mar"),
        ("Around the World [Radio Edit]", "around the world"),
        ("One More Time", "one more time"),
        (None, ""),
    ],
)
def test_norm(raw: str | None, expected: str) -> None:
    assert norm(raw) == expected


def test_is_match_title_and_artist() -> None:
    track = Track(id="1", title="Get Lucky (feat. Pharrell)", artist="Daft Punk, Pharrell Williams")
    assert is_match("Get Lucky", "Daft Punk", track)
    assert is_match("get lucky", None, track)
    assert not is_match("Get Lucky", "Led Zeppelin", track)
    assert not is_match("Lose Yourself to Dance", "Daft Punk", track)


# ---------------------------------------------------------------------------
# Navidrome
# ---------------------------------------------------------------------------


def test_navidrome_search_sends_token_auth_and_parses_songs() -> None:
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return _subsonic({"searchResult3": {"song": SONGS}})

    nd = Navidrome("http://nd:4533/", "woodshed", "pw", _client(handler))
    tracks = nd.search("zeppelin")
    assert [t.id for t in tracks] == ["s1", "s2"]
    assert tracks[0].year == 1971 and tracks[0].length == "8:02" and tracks[1].year is None

    params = seen[0].url.params
    assert seen[0].url.path == "/rest/search3"
    assert params["query"] == "zeppelin" and params["u"] == "woodshed" and params["f"] == "json"
    expected = hashlib.md5(("pw" + params["s"]).encode(), usedforsecurity=False).hexdigest()
    assert params["t"] == expected
    assert "p" not in params  # the password itself never goes on the wire


def test_navidrome_error_status_raises() -> None:
    nd = Navidrome(
        "http://nd",
        "u",
        "p",
        _client(
            lambda r: _subsonic({"error": {"code": 40, "message": "Wrong username"}}, "failed")
        ),
    )
    with pytest.raises(MusicUnavailable, match="Wrong username"):
        nd.search("x")


def test_navidrome_network_error_raises() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with pytest.raises(MusicUnavailable):
        Navidrome("http://nd", "u", "p", _client(handler)).search("x")


def test_navidrome_find_matches_title_and_artist() -> None:
    nd = Navidrome(
        "http://nd", "u", "p", _client(lambda r: _subsonic({"searchResult3": {"song": SONGS}}))
    )
    found = nd.find("Stairway to Heaven", "Led Zeppelin")
    assert found is not None and found.id == "s1"
    assert nd.find("Kashmir", "Led Zeppelin") is None


def test_navidrome_stream_passes_range_and_rejects_errors() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.params["id"] == "bad":
            return httpx.Response(200, json={"subsonic-response": {"status": "failed"}})
        assert req.headers["range"] == "bytes=0-3"
        assert req.url.params["format"] == "raw"
        return httpx.Response(
            206,
            content=b"fLaC",
            headers={"content-type": "audio/flac", "content-range": "bytes 0-3/10"},
        )

    nd = Navidrome("http://nd", "u", "p", _client(handler))
    resp = nd.stream("s1", "bytes=0-3")
    assert resp.status_code == 206 and resp.read() == b"fLaC"
    resp.close()
    with pytest.raises(MusicUnavailable):
        nd.stream("bad", None)


# ---------------------------------------------------------------------------
# Lidarr
# ---------------------------------------------------------------------------

RG = "rg-iv"


class FakeLidarr:
    """A tiny Lidarr: a queue, albums by release group, and a log of writes."""

    def __init__(self) -> None:
        self.queue: list[dict[str, Any]] = []
        self.albums: dict[str, dict[str, Any]] = {}
        self.artists: list[dict[str, Any]] = []
        self.writes: list[tuple[str, str, Any]] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        assert req.headers["x-api-key"] == "key"
        path = req.url.path.removeprefix("/api/v1/")
        if req.method != "GET":
            self.writes.append((req.method, path, json.loads(req.content or b"null")))
            return httpx.Response(201, json={})
        if path == "queue":
            return httpx.Response(200, json={"records": self.queue})
        if path == "album":
            album = self.albums.get(req.url.params["foreignAlbumId"])
            return httpx.Response(200, json=[album] if album else [])
        if path == "album/lookup":
            assert req.url.params["term"] == f"lidarr:{RG}"
            return httpx.Response(
                200,
                json=[
                    {
                        "title": "Led Zeppelin IV",
                        "foreignAlbumId": RG,
                        "artist": {"artistName": "Led Zeppelin", "foreignArtistId": "a-lz"},
                    }
                ],
            )
        if path == "artist":
            return httpx.Response(200, json=self.artists)
        if path == "rootfolder":
            return httpx.Response(200, json=[{"path": "/media/music"}])
        if path in {"qualityprofile", "metadataprofile"}:
            return httpx.Response(200, json=[{"id": 7}])
        return httpx.Response(404)


def _lidarr(fake: FakeLidarr, **kwargs: Any) -> Lidarr:
    return Lidarr("http://lidarr:8686", "key", _client(fake), **kwargs)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("00:03:20", "3 min"),
        ("01:02:03", "1 h 2 min"),
        ("1.02:00:00", "26 h 0 min"),
        ("00:00:20", "under a minute"),
        (None, ""),
        ("soon", ""),
    ],
)
def test_timeleft(raw: Any, expected: str) -> None:
    assert _timeleft(raw) == expected


def test_queue_progress_from_size_left() -> None:
    fake = FakeLidarr()
    fake.queue = [
        {
            "size": 200,
            "sizeleft": 50,
            "timeleft": "00:04:00",
            "status": "downloading",
            "album": {"title": "Discovery", "foreignAlbumId": "rg-d"},
            "artist": {"artistName": "Daft Punk"},
        }
    ]
    [entry] = _lidarr(fake).queue()
    assert (entry.album, entry.artist, entry.percent, entry.timeleft, entry.status) == (
        "Discovery",
        "Daft Punk",
        75,
        "4 min",
        "downloading",
    )


def test_state_downloading_then_importing() -> None:
    fake = FakeLidarr()
    fake.queue = [
        {
            "size": 100,
            "sizeleft": 58,
            "status": "downloading",
            "album": {"title": "IV", "foreignAlbumId": RG},
        }
    ]
    state = _lidarr(fake).state(RG)
    assert state.state == "downloading" and state.percent == 42 and "42%" in state.label
    fake.queue[0].update(sizeleft=0, trackedDownloadState="importPending")
    assert _lidarr(fake).state(RG).state == "importing"


@pytest.mark.parametrize(
    ("album", "state"),
    [
        (None, "none"),
        ({"title": "IV", "monitored": False, "statistics": {"trackCount": 8}}, "none"),
        ({"title": "IV", "monitored": True, "statistics": {"trackCount": 8}}, "wanted"),
        (
            {
                "title": "IV",
                "monitored": True,
                "statistics": {"trackCount": 8, "trackFileCount": 3},
            },
            "partial",
        ),
        (
            {
                "title": "IV",
                "monitored": True,
                "statistics": {"trackCount": 8, "trackFileCount": 8},
            },
            "done",
        ),
    ],
)
def test_state_from_album(album: dict[str, Any] | None, state: str) -> None:
    fake = FakeLidarr()
    if album:
        fake.albums[RG] = {"id": 3, **album}
    assert _lidarr(fake).state(RG).state == state


def test_request_new_artist_adds_album_with_artist_unmonitored() -> None:
    fake = FakeLidarr()
    _lidarr(fake).request(RG)
    [(method, path, body)] = fake.writes
    assert (method, path) == ("POST", "album")
    assert body["foreignAlbumId"] == RG and body["monitored"] is True
    assert body["addOptions"] == {"searchForNewAlbum": True}
    artist = body["artist"]
    assert artist["rootFolderPath"] == "/media/music"
    assert artist["qualityProfileId"] == 7 and artist["metadataProfileId"] == 7
    assert artist["addOptions"]["monitor"] == "none"  # only this album, not the discography


def test_request_uses_configured_profiles() -> None:
    fake = FakeLidarr()
    _lidarr(fake, root_folder="/music", quality_profile_id=2, metadata_profile_id=3).request(RG)
    artist = fake.writes[0][2]["artist"]
    assert (artist["rootFolderPath"], artist["qualityProfileId"], artist["metadataProfileId"]) == (
        "/music",
        2,
        3,
    )


def test_request_known_artist_reuses_it() -> None:
    fake = FakeLidarr()
    fake.artists = [{"id": 11, "artistName": "Led Zeppelin", "foreignArtistId": "a-lz"}]
    _lidarr(fake).request(RG)
    body = fake.writes[0][2]
    assert body["artistId"] == 11 and body["artist"]["id"] == 11


def test_request_existing_album_monitors_and_searches() -> None:
    fake = FakeLidarr()
    fake.albums[RG] = {"id": 3, "monitored": False}
    _lidarr(fake).request(RG)
    assert fake.writes == [
        ("PUT", "album/monitor", {"albumIds": [3], "monitored": True}),
        ("POST", "command", {"name": "AlbumSearch", "albumIds": [3]}),
    ]


def test_request_unknown_album_raises() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[])

    with pytest.raises(MusicUnavailable, match="find"):
        Lidarr("http://l", "key", _client(handler)).request("rg-x")


# ---------------------------------------------------------------------------
# Wiring
# ---------------------------------------------------------------------------


def test_make_music_off_without_settings() -> None:
    music = make_music(Settings())
    assert music.navidrome is None and music.lidarr is None


def test_make_music_on_with_settings() -> None:
    music = make_music(
        Settings(
            NAVIDROME_URL="http://nd",
            NAVIDROME_USER="u",
            NAVIDROME_PASSWORD="p",
            LIDARR_URL="http://l",
            LIDARR_API_KEY="k",
        )
    )
    assert music.navidrome is not None and music.lidarr is not None


# ---------------------------------------------------------------------------
# Other takes and titles
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("title", "alternate"),
    [
        ("Black Dog (Basic Track With Guitar Overdubs)", True),
        ("Desire (The Wanton Song) (Rough Mix)", True),
        ("10 Ribs & All / Carrot Pod Pod (Pod) [Reference Mix]", True),
        ("Bathroom Sound (Track – No Vocal)", True),
        ("Celebration Day - Live", True),
        ("Black Dog (Remaster)", False),
        ("Living Loving Maid (She's Just A Woman)", False),
        ("Get Lucky (Daft Punk Remix)", False),
        ("Hey, Hey, What Can I Do", False),
    ],
)
def test_is_alternate(title: str, alternate: bool) -> None:
    assert is_alternate(title) is alternate


@pytest.mark.parametrize(
    ("title", "clean"),
    [
        ("Black Dog (Remaster)", "Black Dog"),
        ("Kashmir - 2012 Remaster", "Kashmir"),
        ("Presence [Remastered 2015]", "Presence"),
        ("Living Loving Maid (She's Just A Woman)", "Living Loving Maid (She's Just A Woman)"),
        ("(Remaster)", "(Remaster)"),
    ],
)
def test_clean_title(title: str, clean: str) -> None:
    assert clean_title(title) == clean


def test_navidrome_newest_albums_and_album_tracks() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/getAlbumList2"):
            assert req.url.params["type"] == "newest"
            return _subsonic({"albumList2": {"album": [{"id": "al1", "created": "2026-12-01"}]}})
        assert req.url.params["id"] == "al1"
        return _subsonic({"album": {"song": SONGS}})

    nd = Navidrome("http://nd", "u", "p", _client(handler))
    assert nd.newest_albums() == [{"id": "al1", "created": "2026-12-01"}]
    assert [t.id for t in nd.album_tracks("al1")] == [s["id"] for s in SONGS]


# ---------------------------------------------------------------------------
# A download Lidarr couldn't import
# ---------------------------------------------------------------------------


def test_failed_import_is_a_problem_with_its_reason() -> None:
    fake = FakeLidarr()
    fake.queue = [
        {
            "size": 100,
            "sizeleft": 0,
            "status": "completed",
            "trackedDownloadStatus": "warning",
            "trackedDownloadState": "importFailed",
            "statusMessages": [
                {"title": "One or more tracks expected in this release were not imported"},
                {"title": "01 - Immigrant Song.flac", "messages": ["Has unmatched tracks"]},
            ],
            "album": {"title": "Led Zeppelin III", "foreignAlbumId": RG},
            "artist": {"artistName": "Led Zeppelin"},
        }
    ]
    [entry] = _lidarr(fake).queue()
    assert entry.status == "problem"
    assert entry.message.startswith("One or more tracks expected")
    state = _lidarr(fake).state(RG)
    assert state.state == "problem" and "couldn't add it" in state.label

    fake.queue[0]["statusMessages"] = [{"title": "01 - x.flac"}]
    fake.queue[0]["errorMessage"] = ""
    assert _lidarr(fake).queue()[0].message == "Lidarr couldn't add the download."
