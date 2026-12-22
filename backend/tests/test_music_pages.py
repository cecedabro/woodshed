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
from app.music_service import link_items
from app.musicbrainz import Candidate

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
    assert resp.headers["location"] == "/music?synced=1"
    assert "Linked 1 song" in client.get("/music?synced=1").text
    db.expire_all()
    ids = {i.title: i.navidrome_id for i in db.scalars(select(Item))}
    assert ids == {"Stairway to Heaven": "s1", "Kashmir": None}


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
