"""The music stack: Navidrome (search, stream) and Lidarr (request an album, download queue).

Woodshed never acquires media itself. It asks Lidarr to fetch an album (Lidarr and its
download client do the rest) and reads progress from Lidarr's queue; Navidrome serves
what is in the library. Both are optional: without NAVIDROME_URL / LIDARR_URL the
features stay hidden.

Credentials stay on the server. The browser only ever talks to Woodshed.
"""

from __future__ import annotations

import hashlib
import re
import secrets
import unicodedata
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import Settings

TIMEOUT = httpx.Timeout(10.0, connect=3.0)


class MusicUnavailable(Exception):
    """Navidrome or Lidarr didn't answer, or answered with an error."""


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------

_BRACKETS = re.compile(r"\s*[\(\[][^)\]]*[\)\]]")
_SUFFIX = re.compile(r"\s+-\s+.*(remaster|version|edit|mix|live|mono|stereo).*$", re.I)
_NON_WORD = re.compile(r"[^a-z0-9]+")


def norm(text: str | None) -> str:
    """Lower-case, accents and punctuation gone, "(Remastered 2012)" / " - Live" dropped."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = _SUFFIX.sub("", _BRACKETS.sub("", text))
    return _NON_WORD.sub(" ", text.lower()).strip()


def is_match(title: str, artist: str | None, track: Track) -> bool:
    """Same song: titles equal after norm(); the artist, if given, appears in the track's."""
    if norm(title) != norm(track.title):
        return False
    if not artist:
        return True
    a, b = norm(artist), norm(track.artist)
    return bool(a) and (a in b or b in a)


# Words in brackets or after " - " that mark another take of a song, not the song itself.
_ALTERNATE = re.compile(
    r"\b(mix|take|demo|rough|alternate|alt\.|instrumental|backing|basic track|reference"
    r"|rehearsal|outtake|overdub|no vocal|session|orchestra|early version|live)\b",
    re.I,
)
_EXTRA = re.compile(r"[\(\[]([^)\]]*)[\)\]]|\s+-\s+(.*)$")
_REMASTER = re.compile(r"\s*[\(\[][^)\]]*remaster[^)\]]*[\)\]]|\s+-\s+[^-]*remaster.*$", re.I)


def is_alternate(title: str) -> bool:
    """A rough mix, demo, alternate take, live or instrumental version ("(Rough Mix)")."""
    for m in _EXTRA.finditer(title or ""):
        extra = m.group(1) or m.group(2) or ""
        if _ALTERNATE.search(extra) and not re.search(r"\bremix\b", extra, re.I):
            return True
    return False


def clean_title(title: str) -> str:
    """The song's title without "(Remaster)" / " - 2012 Remaster" tags."""
    return _REMASTER.sub("", title or "").strip() or (title or "").strip()


# ---------------------------------------------------------------------------
# Navidrome (Subsonic API)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Track:
    id: str
    title: str
    artist: str
    album: str = ""
    year: int | None = None
    duration: int = 0  # seconds

    @property
    def length(self) -> str:
        return f"{self.duration // 60}:{self.duration % 60:02d}" if self.duration else ""


def _track(song: dict[str, Any]) -> Track:
    year = song.get("year")
    return Track(
        id=str(song.get("id", "")),
        title=str(song.get("title", "")),
        artist=str(song.get("artist", "")),
        album=str(song.get("album", "")),
        year=int(year) if isinstance(year, int) and year > 0 else None,
        duration=int(song.get("duration") or 0),
    )


class Navidrome:
    def __init__(self, url: str, user: str, password: str, client: httpx.Client) -> None:
        self.url = url.rstrip("/")
        self.user = user
        self.password = password
        self.client = client

    def _auth(self) -> dict[str, str]:
        salt = secrets.token_hex(8)
        token = hashlib.md5((self.password + salt).encode(), usedforsecurity=False).hexdigest()
        return {"u": self.user, "t": token, "s": salt, "v": "1.16.1", "c": "woodshed", "f": "json"}

    def _get(self, endpoint: str, **params: Any) -> dict[str, Any]:
        try:
            resp = self.client.get(
                f"{self.url}/rest/{endpoint}", params={**self._auth(), **params}, timeout=TIMEOUT
            )
            resp.raise_for_status()
            body = resp.json().get("subsonic-response", {})
        except (httpx.HTTPError, ValueError) as exc:
            raise MusicUnavailable(f"Navidrome: {exc}") from exc
        if body.get("status") != "ok":
            raise MusicUnavailable(f"Navidrome: {body.get('error', {}).get('message', 'error')}")
        return dict(body)

    def search(self, query: str, count: int = 20, offset: int = 0) -> list[Track]:
        """Songs matching *query*; an empty query lists the whole library, page by page."""
        body = self._get(
            "search3",
            query=query,
            songCount=count,
            songOffset=offset,
            artistCount=0,
            albumCount=0,
        )
        songs = (body.get("searchResult3") or {}).get("song") or []
        return [_track(s) for s in songs]

    def song(self, song_id: str) -> Track:
        return _track(self._get("getSong", id=song_id).get("song") or {})

    def find(self, title: str, artist: str | None) -> Track | None:
        """The library's copy of a song, or None."""
        query = f"{title} {artist or ''}".strip()
        for tracks in (self.search(query), self.search(title)):
            for track in tracks:
                if is_match(title, artist, track):
                    return track
        return None

    def newest_albums(self, size: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        """Albums, most recently added to the library first (each has "id" and "created")."""
        body = self._get("getAlbumList2", type="newest", size=size, offset=offset)
        albums = (body.get("albumList2") or {}).get("album") or []
        return [a for a in albums if isinstance(a, dict)]

    def album_tracks(self, album_id: str) -> list[Track]:
        songs = (self._get("getAlbum", id=album_id).get("album") or {}).get("song") or []
        return [_track(x) for x in songs if isinstance(x, dict)]

    def stream(self, song_id: str, range_header: str | None) -> httpx.Response:
        """Open the original file as a stream (Range passed through so seeking works).

        The caller must close the response.
        """
        headers = {"Range": range_header} if range_header else {}
        request = self.client.build_request(
            "GET",
            f"{self.url}/rest/stream",
            params={**self._auth(), "id": song_id, "format": "raw"},
            headers=headers,
            timeout=httpx.Timeout(30.0, connect=3.0),
        )
        try:
            resp = self.client.send(request, stream=True)
        except httpx.HTTPError as exc:
            raise MusicUnavailable(f"Navidrome: {exc}") from exc
        ctype = resp.headers.get("content-type", "")
        if resp.status_code >= 400 or ctype.startswith(("application/json", "text/xml")):
            resp.close()
            raise MusicUnavailable(f"Navidrome stream: HTTP {resp.status_code}")
        return resp


# ---------------------------------------------------------------------------
# Lidarr
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AlbumState:
    """Where a requested album stands, for the item page."""

    state: str  # none | wanted | downloading | importing | problem | partial | done
    label: str
    percent: int = 0
    timeleft: str = ""
    album: str = ""


@dataclass(frozen=True)
class QueueEntry:
    artist: str
    album: str
    release_group_id: str
    percent: int
    timeleft: str
    status: str  # downloading | queued | paused | stalled | importing | problem
    message: str = ""  # why, for "problem"


def _percent(record: dict[str, Any]) -> int:
    size = float(record.get("size") or 0)
    left = float(record.get("sizeleft") or 0)
    if size <= 0:
        return 0
    return max(0, min(100, round(100 * (size - left) / size)))


def _timeleft(value: Any) -> str:
    """Lidarr's "01:02:03" / "1.02:03:04" → "1 h 2 min"; "" when unknown or done."""
    if not isinstance(value, str) or ":" not in value:
        return ""
    days = 0
    if "." in value.split(":")[0]:
        d, value = value.split(".", 1)
        days = int(d) if d.isdigit() else 0
    parts = value.split(":")
    try:
        h, m = int(parts[0]) + 24 * days, int(parts[1])
    except (ValueError, IndexError):
        return ""
    if h:
        return f"{h} h {m} min"
    return f"{m} min" if m else "under a minute"


_PROBLEM_STATES = {"importFailed", "importBlocked", "failedPending", "failed"}


def _queue_message(record: dict[str, Any]) -> str:
    """Lidarr's first reason for a stuck download, e.g. "Has unmatched tracks"."""
    for m in record.get("statusMessages") or []:
        title = str((m or {}).get("title") or "")
        if title and not title.lower().endswith((".flac", ".mp3", ".m4a", ".ogg")):
            return title
    return str(record.get("errorMessage") or "Lidarr couldn't add the download.")


def _queue_status(record: dict[str, Any]) -> str:
    state = str(record.get("trackedDownloadState") or "")
    if state in _PROBLEM_STATES or record.get("status") == "failed":
        return "problem"
    if state in {"importPending", "importing"}:
        return "importing"
    status = str(record.get("status") or "")
    return {"queued": "queued", "paused": "paused", "warning": "stalled"}.get(status, "downloading")


class Lidarr:
    def __init__(
        self,
        url: str,
        api_key: str,
        client: httpx.Client,
        root_folder: str = "",
        quality_profile_id: int = 0,
        metadata_profile_id: int = 0,
    ) -> None:
        self.url = url.rstrip("/")
        self.api_key = api_key
        self.client = client
        self.root_folder = root_folder
        self.quality_profile_id = quality_profile_id
        self.metadata_profile_id = metadata_profile_id

    def _call(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            resp = self.client.request(
                method,
                f"{self.url}/api/v1/{path}",
                headers={"X-Api-Key": self.api_key},
                timeout=TIMEOUT,
                **kwargs,
            )
            resp.raise_for_status()
            return resp.json() if resp.content else None
        except (httpx.HTTPError, ValueError) as exc:
            raise MusicUnavailable(f"Lidarr: {exc}") from exc

    # -- reading ----------------------------------------------------------------

    def album(self, release_group_id: str) -> dict[str, Any] | None:
        found = self._call("GET", "album", params={"foreignAlbumId": release_group_id})
        return found[0] if isinstance(found, list) and found else None

    def queue(self) -> list[QueueEntry]:
        body = self._call(
            "GET",
            "queue",
            params={"pageSize": 100, "includeAlbum": "true", "includeArtist": "true"},
        )
        entries = []
        for r in (body or {}).get("records") or []:
            album = r.get("album") or {}
            entries.append(
                QueueEntry(
                    artist=str((r.get("artist") or {}).get("artistName") or ""),
                    album=str(album.get("title") or r.get("title") or ""),
                    release_group_id=str(album.get("foreignAlbumId") or ""),
                    percent=_percent(r),
                    timeleft=_timeleft(r.get("timeleft")),
                    status=_queue_status(r),
                    message=_queue_message(r) if _queue_status(r) == "problem" else "",
                )
            )
        return entries

    def state(self, release_group_id: str) -> AlbumState:
        for entry in self.queue():
            if entry.release_group_id == release_group_id and entry.status == "problem":
                return AlbumState(
                    "problem",
                    f"Downloaded, but Lidarr couldn't add it: {entry.message}",
                    album=entry.album,
                )
            if entry.release_group_id == release_group_id:
                label = {
                    "importing": "Downloaded, adding to the library",
                    "queued": "Waiting to download",
                    "paused": "Download paused",
                    "stalled": "Download stalled",
                }.get(entry.status, f"Downloading {entry.percent}%")
                return AlbumState(
                    "importing" if entry.status == "importing" else "downloading",
                    label,
                    entry.percent,
                    entry.timeleft,
                    entry.album,
                )
        album = self.album(release_group_id)
        if album is None:
            return AlbumState("none", "Not in the music library")
        title = str(album.get("title") or "")
        stats = album.get("statistics") or {}
        have, total = int(stats.get("trackFileCount") or 0), int(stats.get("trackCount") or 0)
        if total and have >= total:
            return AlbumState("done", "In the music library", 100, album=title)
        if have:
            return AlbumState("partial", f"{have} of {total} tracks in the library", album=title)
        if album.get("monitored"):
            return AlbumState("wanted", "Requested, looking for a download", album=title)
        return AlbumState("none", "Not requested yet", album=title)

    # -- requesting -------------------------------------------------------------

    def _defaults(self) -> tuple[str, int, int]:
        root = self.root_folder
        if not root:
            folders = self._call("GET", "rootfolder") or []
            if not folders:
                raise MusicUnavailable("Lidarr has no root folder")
            root = str(folders[0]["path"])
        quality = self.quality_profile_id or int(self._call("GET", "qualityprofile")[0]["id"])
        metadata = self.metadata_profile_id or int(self._call("GET", "metadataprofile")[0]["id"])
        return root, quality, metadata

    def request(self, release_group_id: str) -> None:
        """Have Lidarr fetch this album: monitor it (adding the artist if needed) and search."""
        existing = self.album(release_group_id)
        if existing is not None:
            album_id = int(existing["id"])
            if not existing.get("monitored"):
                self._call("PUT", "album/monitor", json={"albumIds": [album_id], "monitored": True})
            self._call("POST", "command", json={"name": "AlbumSearch", "albumIds": [album_id]})
            return
        found = self._call("GET", "album/lookup", params={"term": f"lidarr:{release_group_id}"})
        if not found:
            raise MusicUnavailable("Lidarr couldn't find that album")
        album = dict(found[0])
        artist = dict(album.get("artist") or {})
        known = self._call("GET", "artist", params={"mbId": artist.get("foreignArtistId", "")})
        if known:
            artist = dict(known[0])
        else:
            root, quality, metadata = self._defaults()
            artist.update(
                qualityProfileId=quality,
                metadataProfileId=metadata,
                rootFolderPath=root,
                monitored=True,
                monitorNewItems="none",
                addOptions={"monitor": "none", "searchForMissingAlbums": False},
            )
        album.update(
            artist=artist,
            monitored=True,
            anyReleaseOk=True,
            addOptions={"searchForNewAlbum": True},
        )
        if known:
            album["artistId"] = artist["id"]
        self._call("POST", "album", json=album)


# ---------------------------------------------------------------------------
# Wiring
# ---------------------------------------------------------------------------


@dataclass
class Music:
    navidrome: Navidrome | None
    lidarr: Lidarr | None


def make_music(settings: Settings, client: httpx.Client | None = None) -> Music:
    client = client or httpx.Client(follow_redirects=False)
    navidrome = None
    if settings.NAVIDROME_URL and settings.NAVIDROME_USER and settings.NAVIDROME_PASSWORD:
        navidrome = Navidrome(
            settings.NAVIDROME_URL, settings.NAVIDROME_USER, settings.NAVIDROME_PASSWORD, client
        )
    lidarr = None
    if settings.LIDARR_URL and settings.LIDARR_API_KEY:
        lidarr = Lidarr(
            settings.LIDARR_URL,
            settings.LIDARR_API_KEY,
            client,
            settings.LIDARR_ROOT_FOLDER,
            settings.LIDARR_QUALITY_PROFILE_ID,
            settings.LIDARR_METADATA_PROFILE_ID,
        )
    return Music(navidrome, lidarr)
