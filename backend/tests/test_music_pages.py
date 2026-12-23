"""Music library pages (SPEC 19), with fake Navidrome / Lidarr clients on app.state.music."""

from collections.abc import Iterator
from unittest.mock import ANY, patch

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Item
from app.music import AlbumState, Music, MusicUnavailable, QueueEntry, Track
from app.music_service import import_new_albums, import_tracks, link_items
from app.musicbrainz import Candidate, MBUnavailable

STAIRWAY = Track(
    id="s1",
    title="Stairway to Heaven",
    artist="Led Zeppelin",
    album="Led Zeppelin IV",
    year=1971,
    duration=482,
)
DOG = Track(id="s2", title="Black Dog", artist="Led Zeppelin", album="Led Zeppelin IV")


class FakeNavidrome:
    def __init__(self, tracks: list[Track]) -> None:
        self.tracks = tracks
        self.down = False
        self.ranges: list[str | None] = []
        # albums, newest first: (id, created, tracks)
        self.albums: list[tuple[str, str, list[Track]]] = [
            ("al-iv", "2026-12-01T10:00:00Z", tracks)
        ]

    def newest_albums(self, size: int = 50, offset: int = 0) -> list[dict[str, str]]:
        self._check()
        return [{"id": a, "created": c} for a, c, _ in self.albums][offset : offset + size]

    def album_tracks(self, album_id: str) -> list[Track]:
        self._check()
        return next((t for a, _, t in self.albums if a == album_id), [])

    def _check(self) -> None:
        if self.down:
            raise MusicUnavailable("down")

    def search(self, query: str, count: int = 20, offset: int = 0) -> list[Track]:
        self._check()
        q = query.lower()
        return [t for t in self.tracks if not q or q in f"{t.title} {t.artist} {t.album}".lower()]

    def song(self, song_id: str) -> Track:
        self._check()
        return next((t for t in self.tracks if t.id == song_id), Track(id="", title="", artist=""))

    def find(self, title: str, artist: str | None) -> Track | None:
        self._check()
        return next((t for t in self.tracks if t.title.lower() == title.lower()), None)

    def stream(self, song_id: str, range_header: str | None) -> httpx.Response:
        self.ranges.append(range_header)
        return httpx.Response(
            206,
            content=b"0123",
            headers={
                "content-type": "audio/flac",
                "content-range": "bytes 0-3/10",
                "accept-ranges": "bytes",
                "x-secret": "no",
            },
        )


class FakeLidarr:
    def __init__(self) -> None:
        self.states: dict[str, AlbumState] = {}
        self.requested: list[str] = []
        self.entries: list[QueueEntry] = []

    def state(self, rgid: str) -> AlbumState:
        return self.states.get(rgid, AlbumState("none", "Not requested yet"))

    def request(self, rgid: str) -> None:
        self.requested.append(rgid)
        self.states[rgid] = AlbumState("wanted", "Requested, looking for a download")

    def queue(self) -> list[QueueEntry]:
        return self.entries


@pytest.fixture(autouse=True)
def _offline_musicbrainz() -> Iterator[None]:
    """No test here reaches the real MusicBrainz: it is down unless a test patches it."""
    with (
        patch("app.routes.music.search", side_effect=MBUnavailable("offline in tests")),
        patch("app.routes.music.album_with_track", return_value=None),
    ):
        yield


@pytest.fixture()
def nd(app: FastAPI) -> Iterator[FakeNavidrome]:
    fake = FakeNavidrome([STAIRWAY, DOG])
    lidarr = FakeLidarr()
    app.state.music = Music(fake, lidarr)  # type: ignore[arg-type]
    yield fake


@pytest.fixture()
def lidarr(app: FastAPI, nd: FakeNavidrome) -> FakeLidarr:
    return app.state.music.lidarr  # type: ignore[no-any-return]


def _song(db: Session, title: str, **kw: object) -> Item:
    item = Item(kind="song", title=title, artist=kw.pop("artist", "Led Zeppelin"), **kw)
    db.add(item)
    db.commit()
    return item


# ---------------------------------------------------------------------------
# Off by default
# ---------------------------------------------------------------------------


def test_off_without_settings(client: TestClient, db: Session) -> None:
    item = _song(db, "Stairway to Heaven")
    assert 'href="/music"' not in client.get("/library").text
    assert "/music" not in client.get(f"/items/{item.id}").text
    assert "Not connected" in client.get("/music").text
    assert client.get(f"/items/{item.id}/ear").status_code == 404


# ---------------------------------------------------------------------------
# /music
# ---------------------------------------------------------------------------


def test_music_page_lists_and_searches(client: TestClient, nd: FakeNavidrome) -> None:
    page = client.get("/music").text
    assert "Stairway to Heaven" in page and "Black Dog" in page
    assert 'href="/music"' in client.get("/library").text

    partial = client.get("/music?q=dog", headers={"HX-Request": "true"})
    assert "Black Dog" in partial.text and "Stairway" not in partial.text
    assert "<html" not in partial.text and partial.headers["vary"] == "HX-Request"
    assert "No matches" in client.get("/music?q=kashmir", headers={"HX-Request": "true"}).text


def test_music_page_when_navidrome_down(client: TestClient, nd: FakeNavidrome) -> None:
    nd.down = True
    assert "didn" in client.get("/music").text  # "The music library didn't answer."


def test_add_track_creates_linked_song_once(
    client: TestClient, nd: FakeNavidrome, db: Session
) -> None:
    resp = client.post("/music/add/s1", follow_redirects=False)
    assert resp.status_code == 303
    item = db.scalar(select(Item).where(Item.navidrome_id == "s1"))
    assert item is not None and (item.title, item.artist, item.year, item.kind) == (
        "Stairway to Heaven",
        "Led Zeppelin",
        1971,
        "song",
    )
    assert resp.headers["location"] == f"/items/{item.id}"
    again = client.post("/music/add/s1", follow_redirects=False)
    assert again.headers["location"] == f"/items/{item.id}"
    assert len(db.scalars(select(Item)).all()) == 1
    assert "In Woodshed" in client.get("/music").text


def test_add_unknown_track_404(client: TestClient, nd: FakeNavidrome) -> None:
    assert client.post("/music/add/nope").status_code == 404


def test_queue_partial(client: TestClient, lidarr: FakeLidarr) -> None:
    assert "Nothing downloading" in client.get("/music/queue").text
    lidarr.entries = [QueueEntry("Daft Punk", "Discovery", "rg-d", 42, "3 min", "downloading")]
    body = client.get("/music/queue").text
    assert "Discovery" in body and 'value="42"' in body and "3 min left" in body


def test_sync_links_songs(client: TestClient, nd: FakeNavidrome, db: Session) -> None:
    _song(db, "Stairway to Heaven")
    _song(db, "Kashmir")
    resp = client.post("/music/sync", follow_redirects=False)
    # Stairway gets linked; Black Dog (new in the library) gets added
    assert resp.headers["location"] == "/music?synced=1&added=1"
    assert "Linked 1 song, added 1 new song" in client.get(resp.headers["location"]).text
    db.expire_all()
    ids = {i.title: i.navidrome_id for i in db.scalars(select(Item))}
    assert ids == {"Stairway to Heaven": "s1", "Kashmir": None, "Black Dog": "s2"}


def test_link_items_skips_exercises_and_fills_year(nd: FakeNavidrome, db: Session) -> None:
    _song(db, "Stairway to Heaven")
    db.add(Item(kind="exercise", title="Black Dog"))
    db.commit()
    assert link_items(db, nd) == 1  # type: ignore[arg-type]
    song = db.scalar(select(Item).where(Item.title == "Stairway to Heaven"))
    assert song is not None and song.year == 1971


# ---------------------------------------------------------------------------
# The item page
# ---------------------------------------------------------------------------


def test_item_page_loads_music_section(client: TestClient, nd: FakeNavidrome, db: Session) -> None:
    item = _song(db, "Kashmir")
    assert f'hx-get="/items/{item.id}/music"' in client.get(f"/items/{item.id}").text


def test_item_music_links_on_view(client: TestClient, nd: FakeNavidrome, db: Session) -> None:
    item = _song(db, "Black Dog")
    body = client.get(f"/items/{item.id}/music").text
    assert "In your music library" in body and f'href="/items/{item.id}/ear"' in body
    db.expire_all()
    assert db.get(Item, item.id).navidrome_id == "s2"  # type: ignore[union-attr]


def test_item_music_offers_request(client: TestClient, lidarr: FakeLidarr, db: Session) -> None:
    item = _song(db, "Kashmir", release_group_id="rg-pg")
    body = client.get(f"/items/{item.id}/music").text
    assert "Not requested yet" in body and f'hx-post="/items/{item.id}/music/request"' in body
    assert "hx-trigger" not in body.split(">")[0]  # nothing to poll for yet

    body = client.post(f"/items/{item.id}/music/request").text
    assert lidarr.requested == ["rg-pg"]
    assert "looking for a download" in body and 'hx-trigger="every 30s"' in body
    db.expire_all()
    assert db.get(Item, item.id).music_requested_at is not None  # type: ignore[union-attr]


def test_item_music_shows_download_progress(
    client: TestClient, lidarr: FakeLidarr, db: Session
) -> None:
    item = _song(db, "Kashmir", release_group_id="rg-pg")
    lidarr.states["rg-pg"] = AlbumState(
        "downloading", "Downloading 42%", 42, "3 min", "Physical Graffiti"
    )
    body = client.get(f"/items/{item.id}/music").text
    assert 'value="42"' in body and "3 min left" in body and 'hx-trigger="every 5s"' in body


def test_request_without_release_group_asks_musicbrainz(
    client: TestClient, lidarr: FakeLidarr, db: Session
) -> None:
    item = _song(db, "Kashmir")
    match = Candidate("mb-1", "Kashmir", "Led Zeppelin", 1975, "8:37", "rg-pg", 100, "1975-02-24")
    with patch("app.routes.music.search", return_value=[match]):
        client.post(f"/items/{item.id}/music/request")
    assert lidarr.requested == ["rg-pg"]
    db.expire_all()
    assert db.get(Item, item.id).release_group_id == "rg-pg"  # type: ignore[union-attr]

    with patch("app.routes.music.search", return_value=[]):
        body = client.post(f"/items/{_song(db, 'Nope').id}/music/request").text
    assert "Couldn" in body and lidarr.requested == ["rg-pg"]


def test_request_asks_for_the_studio_album_not_the_single(
    client: TestClient, lidarr: FakeLidarr, db: Session
) -> None:
    # MusicBrainz lists the single first; the artist's album with the song wins.
    single = Candidate(
        "mb-2",
        "Good Times Bad Times",
        "Led Zeppelin",
        1969,
        "2:46",
        "rg-single",
        100,
        "1969",
        artist_id="lz",
    )
    item = _song(db, "Good Times Bad Times")
    with (
        patch("app.routes.music.search", return_value=[single]),
        patch("app.routes.music.album_with_track", return_value="rg-debut") as albums,
    ):
        client.post(f"/items/{item.id}/music/request")
    assert lidarr.requested == ["rg-debut"]
    albums.assert_called_once_with("Good Times Bad Times", "lz", settings=ANY)

    # No studio album has it (only singles or compilations): the first release's group.
    other = _song(db, "B-side")
    with (
        patch("app.routes.music.search", return_value=[single]),
        patch("app.routes.music.album_with_track", return_value=None),
    ):
        client.post(f"/items/{other.id}/music/request")
    assert lidarr.requested == ["rg-debut", "rg-single"]


# ---------------------------------------------------------------------------
# Streaming and the ear page
# ---------------------------------------------------------------------------


def test_stream_proxies_with_range(client: TestClient, nd: FakeNavidrome, db: Session) -> None:
    item = _song(db, "Stairway to Heaven", navidrome_id="s1")
    resp = client.get(f"/items/{item.id}/music/stream", headers={"Range": "bytes=0-3"})
    assert resp.status_code == 206 and resp.content == b"0123"
    assert resp.headers["content-range"] == "bytes 0-3/10"
    assert "x-secret" not in resp.headers
    assert nd.ranges == ["bytes=0-3"]


def test_stream_404_when_not_linked(client: TestClient, nd: FakeNavidrome, db: Session) -> None:
    item = _song(db, "Kashmir")
    assert client.get(f"/items/{item.id}/music/stream").status_code == 404


def test_ear_page_plays_library_track(client: TestClient, nd: FakeNavidrome, db: Session) -> None:
    item = _song(db, "Stairway to Heaven", navidrome_id="s1")
    body = client.get(f"/items/{item.id}/ear").text
    assert f'src="/items/{item.id}/music/stream"' in body
    assert 'data-attachment-id="nd-s1"' in body  # markers are kept per track


def test_requested_shows_as_requested_before_lidarr_has_it(
    client: TestClient, lidarr: FakeLidarr, db: Session
) -> None:
    from datetime import UTC, datetime

    item = _song(db, "Kashmir", release_group_id="rg-pg", music_requested_at=datetime.now(UTC))
    body = client.get(f"/items/{item.id}/music").text
    assert "looking for a download" in body and "Get this album" not in body


def test_request_lidarr_down_shows_error(
    client: TestClient, lidarr: FakeLidarr, db: Session
) -> None:
    def down(rgid: str) -> None:
        raise MusicUnavailable("Lidarr: refused")

    lidarr.request = down  # type: ignore[method-assign]
    item = _song(db, "Kashmir", release_group_id="rg-pg")
    body = client.post(f"/items/{item.id}/music/request").text
    assert "Lidarr didn" in body
    db.expire_all()
    assert db.get(Item, item.id).music_requested_at is None  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# Importing new library albums
# ---------------------------------------------------------------------------


def test_import_new_albums_once_and_respects_deletions(nd: FakeNavidrome, db: Session) -> None:
    assert import_new_albums(db, nd) == 2  # type: ignore[arg-type]
    assert import_new_albums(db, nd) == 0  # type: ignore[arg-type]
    dog = db.scalar(select(Item).where(Item.title == "Black Dog"))
    assert dog is not None
    db.delete(dog)
    db.commit()
    assert import_new_albums(db, nd) == 0  # type: ignore[arg-type]  # stays deleted

    kashmir = Track(id="s9", title="Kashmir (Remaster)", artist="Led Zeppelin")
    nd.albums.insert(0, ("al-pg", "2026-12-20T10:00:00Z", [kashmir]))
    assert import_new_albums(db, nd) == 1  # type: ignore[arg-type]
    assert db.scalar(select(Item).where(Item.navidrome_id == "s9")).title == "Kashmir"  # type: ignore[union-attr]


def test_import_skips_other_takes_and_links_songs_already_there(
    nd: FakeNavidrome, db: Session
) -> None:
    mine = _song(db, "Good Times Bad Times")
    tracks = [
        Track(id="t1", title="Black Dog (Basic Track With Guitar Overdubs)", artist="Led Zeppelin"),
        Track(id="t2", title="Black Dog (Remaster)", artist="Led Zeppelin"),
        Track(id="t3", title="Bathroom Sound (Track – No Vocal)", artist="Led Zeppelin"),
        Track(id="t4", title="Good Times Bad Times (Remaster)", artist="Led Zeppelin"),
        Track(id="t5", title="Black Dog", artist="Led Zeppelin"),  # same song again
    ]
    assert import_tracks(db, tracks) == 1
    songs = {i.title: i.navidrome_id for i in db.scalars(select(Item))}
    assert songs == {"Good Times Bad Times": "t4", "Black Dog": "t2"}
    db.refresh(mine)
    assert mine.navidrome_id == "t4"


# ---------------------------------------------------------------------------
# Get a song
# ---------------------------------------------------------------------------


def test_get_a_song_already_in_the_library_links_it(
    client: TestClient, lidarr: FakeLidarr, db: Session
) -> None:
    resp = client.post(
        "/music/get", data={"title": "black dog", "artist": "Led Zeppelin"}, follow_redirects=False
    )
    item = db.scalar(select(Item).where(Item.navidrome_id == "s2"))
    assert item is not None and resp.headers["location"] == f"/items/{item.id}"
    assert lidarr.requested == []
    # asking again opens the same song
    again = client.post("/music/get", data={"title": "Black Dog"}, follow_redirects=False)
    assert again.headers["location"] == f"/items/{item.id}"
    assert len(list(db.scalars(select(Item)))) == 1


def test_get_a_new_song_requests_its_album(
    client: TestClient, lidarr: FakeLidarr, db: Session
) -> None:
    single = Candidate(
        "mb-2",
        "Good Times Bad Times",
        "Led Zeppelin",
        1969,
        "2:46",
        "rg-single",
        100,
        "1969",
        artist_id="lz",
    )
    with (
        patch("app.routes.music.search", return_value=[single]),
        patch("app.routes.music.album_with_track", return_value="rg-debut"),
    ):
        resp = client.post(
            "/music/get",
            data={"title": "Good Times Bad Times", "artist": "Led Zeppelin"},
            follow_redirects=False,
        )
    item = db.scalar(select(Item).where(Item.title == "Good Times Bad Times"))
    assert item is not None and resp.headers["location"] == f"/items/{item.id}"
    assert lidarr.requested == ["rg-debut"]
    assert item.release_group_id == "rg-debut" and item.music_requested_at is not None


def test_get_a_song_when_musicbrainz_is_down(
    client: TestClient, lidarr: FakeLidarr, db: Session
) -> None:
    with patch("app.routes.music.search", side_effect=MBUnavailable("HTTP 503")):
        resp = client.post(
            "/music/get",
            data={"title": "Kashmir", "artist": "Led Zeppelin"},
            follow_redirects=False,
        )
    item = db.scalar(select(Item).where(Item.title == "Kashmir"))
    assert item is not None  # the song is kept, so it can be requested later
    page = client.get(resp.headers["location"]).text
    assert "MusicBrainz didn" in page and 'value="Kashmir"' in page
    assert f'href="/items/{item.id}"' in page
    assert lidarr.requested == []

    empty = client.post("/music/get", data={"title": "  "}, follow_redirects=False)
    assert "get_error=" in empty.headers["location"]


def test_request_prefers_the_album_over_the_items_own_release_group(
    client: TestClient, lidarr: FakeLidarr, db: Session
) -> None:
    # Picked in the new-item form: the item's release group is the single.
    item = _song(db, "Good Times Bad Times", release_group_id="rg-single")
    found = [
        Candidate(
            "mb",
            "Good Times Bad Times",
            "Led Zeppelin",
            1969,
            "",
            "rg-single",
            100,
            "1969",
            artist_id="lz",
        )
    ]
    with (
        patch("app.routes.music.search", return_value=found),
        patch("app.routes.music.album_with_track", return_value="rg-debut"),
    ):
        client.post(f"/items/{item.id}/music/request")
    assert lidarr.requested == ["rg-debut"]

    # MusicBrainz down: the item's own release group is the fallback.
    other = _song(db, "Communication Breakdown", release_group_id="rg-own")
    with patch("app.routes.music.search", side_effect=MBUnavailable("HTTP 503")):
        client.post(f"/items/{other.id}/music/request")
    assert lidarr.requested == ["rg-debut", "rg-own"]


# ---------------------------------------------------------------------------
# Lidarr problems
# ---------------------------------------------------------------------------


def test_queue_and_item_show_a_failed_import(
    client: TestClient, lidarr: FakeLidarr, db: Session
) -> None:
    lidarr.entries = [
        QueueEntry(
            "Led Zeppelin", "Led Zeppelin III", "rg-3", 100, "", "problem", "Has unmatched tracks"
        )
    ]
    body = client.get("/music/queue").text
    assert "Needs a look in Lidarr" in body and "Has unmatched tracks" in body
    assert "<progress" not in body

    item = _song(db, "Gallows Pole", release_group_id="rg-3")
    lidarr.states["rg-3"] = AlbumState(
        "problem", "Downloaded, but Lidarr couldn't add it: Has unmatched tracks"
    )
    section = client.get(f"/items/{item.id}/music").text
    assert "couldn" in section and "Activity" in section and 'hx-trigger="every 30s"' in section
