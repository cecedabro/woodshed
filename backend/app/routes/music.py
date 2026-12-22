"""The music library: Navidrome + Lidarr behind Woodshed (SPEC 19).

Routes:
  GET  /music                       search the music library, downloads, sync
  GET  /music/queue                 the downloads list (partial, polled)
  POST /music/add/{song_id}         make a library track a Woodshed song
  POST /music/sync                  link Woodshed songs to library tracks now
  GET  /items/{id}/music            the item page's "Music library" section (partial)
  POST /items/{id}/music/request    ask Lidarr for the item's album
  GET  /items/{id}/music/stream     the linked track's audio (proxied, Range passes through)
  GET  /items/{id}/ear              practise the linked track by ear
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response, StreamingResponse

from app.models import Item
from app.music import AlbumState, Music, MusicUnavailable, Track
from app.music_service import add_track, link_item, link_items, linked_ids
from app.musicbrainz import MBUnavailable, album_with_track, build_query, search
from app.templating import env, get_theme
from app.tools import EAR_RATES

router = APIRouter()

PASS_HEADERS = ("content-type", "content-length", "content-range", "accept-ranges", "etag")


def _music(request: Request) -> Music:
    return request.app.state.music  # type: ignore[no-any-return]


def _render(request: Request, template: str, **context: Any) -> HTMLResponse:
    return HTMLResponse(env.get_template(template).render(theme=get_theme(request.app), **context))


def _item(request: Request, item_id: int) -> Item:
    with request.app.state.sessionmaker() as db:
        item: Item | None = db.get(Item, item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Item not found")
        db.expunge(item)
    return item


# ---------------------------------------------------------------------------
# /music
# ---------------------------------------------------------------------------


def _results(request: Request, q: str) -> dict[str, Any]:
    navidrome = _music(request).navidrome
    tracks: list[Track] = []
    error = ""
    if navidrome is not None:
        try:
            tracks = navidrome.search(q.strip(), count=40)
        except MusicUnavailable:
            error = "The music library didn't answer."
    with request.app.state.sessionmaker() as db:
        in_woodshed = linked_ids(db, [t.id for t in tracks])
    return {"tracks": tracks, "in_woodshed": in_woodshed, "error": error, "q": q}


@router.get("/music", response_model=None)
def get_music(request: Request, q: str = "", synced: int | None = None) -> HTMLResponse:
    music = _music(request)
    context = _results(request, q)
    if request.headers.get("HX-Request") and not request.headers.get("HX-History-Restore-Request"):
        resp = _render(request, "partials/music_results.html", **context)
    else:
        resp = _render(
            request,
            "music.html",
            active="items",
            enabled=music.navidrome is not None,
            lidarr=music.lidarr is not None,
            synced=synced,
            **context,
        )
    resp.headers["Vary"] = "HX-Request"
    return resp


@router.get("/music/queue", response_model=None)
def get_music_queue(request: Request) -> HTMLResponse:
    lidarr = _music(request).lidarr
    entries = []
    error = ""
    if lidarr is not None:
        try:
            entries = lidarr.queue()
        except MusicUnavailable:
            error = "Lidarr didn't answer."
    return _render(request, "partials/music_queue.html", entries=entries, error=error)


@router.post("/music/add/{song_id}", response_model=None)
def post_music_add(request: Request, song_id: str) -> RedirectResponse:
    navidrome = _music(request).navidrome
    if navidrome is None:
        raise HTTPException(status_code=404, detail="No music library")
    try:
        track = navidrome.song(song_id)
    except MusicUnavailable as exc:
        raise HTTPException(status_code=502, detail="The music library didn't answer") from exc
    if not track.id:
        raise HTTPException(status_code=404, detail="No such track")
    with request.app.state.sessionmaker() as db:
        item = add_track(db, track)
        item_id = item.id
    return RedirectResponse(f"/items/{item_id}", status_code=303)


@router.post("/music/sync", response_model=None)
def post_music_sync(request: Request) -> RedirectResponse:
    navidrome = _music(request).navidrome
    if navidrome is None:
        return RedirectResponse("/music", status_code=303)
    try:
        with request.app.state.sessionmaker() as db:
            n = link_items(db, navidrome)
    except MusicUnavailable:
        n = -1
    return RedirectResponse(f"/music?synced={n}", status_code=303)


# ---------------------------------------------------------------------------
# The item page
# ---------------------------------------------------------------------------


def _item_music_context(request: Request, item: Item) -> dict[str, Any]:
    """What the "Music library" section shows for *item*."""
    music = _music(request)
    track: Track | None = None
    state: AlbumState | None = None
    error = ""
    try:
        if music.navidrome is not None:
            if item.navidrome_id:
                track = music.navidrome.song(item.navidrome_id)
            else:
                with request.app.state.sessionmaker() as db:
                    fresh = db.get(Item, item.id)
                    if fresh is not None and link_item(fresh, music.navidrome):
                        db.commit()
                        track = music.navidrome.song(fresh.navidrome_id or "")
        if track is None and music.lidarr is not None and item.kind == "song":
            state = (
                music.lidarr.state(item.release_group_id)
                if item.release_group_id
                else AlbumState("none", "Not in the music library")
            )
        if state is not None and state.state == "none" and item.music_requested_at is not None:
            # Requested, but Lidarr doesn't show the album yet.
            state = AlbumState("wanted", "Requested, looking for a download", album=state.album)
    except MusicUnavailable:
        error = "The music library didn't answer."
    # Keep polling while something is on its way.
    poll = ""
    if state is not None and state.state in {"downloading", "importing"}:
        poll = "every 5s"
    elif (
        state is not None
        and state.state in {"wanted", "partial", "done"}
        or (track is None and item.music_requested_at is not None and not error)
    ):
        poll = "every 30s"
    return {
        "item": item,
        "track": track,
        "state": state,
        "error": error,
        "poll": poll,
        "can_request": music.lidarr is not None,
    }


@router.get("/items/{item_id}/music", response_model=None)
def get_item_music(request: Request, item_id: int) -> HTMLResponse:
    item = _item(request, item_id)
    return _render(request, "partials/item_music.html", **_item_music_context(request, item))


def _find_release_group(request: Request, item: Item) -> str:
    """The album of the song's best MusicBrainz match (raises LookupError when none).

    The artist's earliest studio album with the song wins; when there is none (a song
    only on singles or compilations), the release MusicBrainz lists first.
    """
    settings = request.app.state.settings
    found = search(build_query(item.title, item.artist), settings=settings)
    best = next((c for c in found if c.artist_id), None)
    if best is not None and best.artist_id:
        album = album_with_track(best.title, best.artist_id, settings=settings)
        if album:
            return album
    for c in found:
        if c.release_group_id:
            return c.release_group_id
    raise LookupError(item.title)


@router.post("/items/{item_id}/music/request", response_model=None)
def post_item_music_request(request: Request, item_id: int) -> HTMLResponse:
    lidarr = _music(request).lidarr
    item = _item(request, item_id)
    if lidarr is None or item.kind != "song":
        raise HTTPException(status_code=404, detail="Nothing to request")
    error = ""
    try:
        rgid = item.release_group_id or _find_release_group(request, item)
        lidarr.request(rgid)
    except MBUnavailable:
        error = "MusicBrainz didn't answer. Try again in a minute."
    except LookupError:
        error = "Couldn't find this song on MusicBrainz. Check the title and artist."
    except MusicUnavailable as exc:
        error = (
            "Lidarr couldn't find that album."
            if "find" in str(exc)
            else "Lidarr didn't answer. Try again later."
        )
    else:
        with request.app.state.sessionmaker() as db:
            fresh = db.get(Item, item_id)
            if fresh is not None:
                fresh.music_requested_at = datetime.now(UTC)
                fresh.release_group_id = rgid
                item.release_group_id = rgid
                db.commit()
                item.music_requested_at = fresh.music_requested_at
    context = _item_music_context(request, item)
    if error:
        context["error"] = error
    return _render(request, "partials/item_music.html", **context)


@router.get("/items/{item_id}/music/stream", response_model=None)
def get_item_music_stream(request: Request, item_id: int) -> Response:
    navidrome = _music(request).navidrome
    item = _item(request, item_id)
    if navidrome is None or not item.navidrome_id:
        raise HTTPException(status_code=404, detail="Not in the music library")
    try:
        upstream = navidrome.stream(item.navidrome_id, request.headers.get("range"))
    except MusicUnavailable as exc:
        raise HTTPException(status_code=502, detail="The music library didn't answer") from exc

    def body() -> Iterator[bytes]:
        try:
            yield from upstream.iter_bytes(64 * 1024)
        finally:
            upstream.close()

    headers = {k: v for k, v in upstream.headers.items() if k.lower() in PASS_HEADERS}
    headers["Cache-Control"] = "private, max-age=3600"
    return StreamingResponse(body(), status_code=upstream.status_code, headers=headers)


@router.get("/items/{item_id}/ear", response_model=None)
def get_item_ear_library(request: Request, item_id: int) -> HTMLResponse:
    item = _item(request, item_id)
    if _music(request).navidrome is None or not item.navidrome_id:
        raise HTTPException(status_code=404, detail="Not in the music library")
    rates = [(rate, f"{round(rate * 100)}\u00a0%") for rate in EAR_RATES]
    return _render(
        request,
        "items_ear.html",
        active="library",
        item=item,
        ear_key=f"nd-{item.navidrome_id}",
        ear_label="From your music library",
        ear_src=f"/items/{item.id}/music/stream",
        rates=rates,
    )
