"""Keeping Woodshed's library and the music library in step (SPEC 19).

- link_items: songs in Woodshed get the id of their track in Navidrome (title + artist match).
- add_track: a Navidrome track becomes a Woodshed song (or opens the one already linked).
- import_new_albums: albums new in Navidrome become Woodshed songs (other takes skipped).
- start_sync: link_items (+ import_new_albums) every MUSIC_SYNC_MINUTES in a background thread.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Item, Setting
from app.music import MusicUnavailable, Navidrome, Track, clean_title, is_alternate, norm

log = logging.getLogger(__name__)


def link_item(item: Item, navidrome: Navidrome) -> bool:
    """Link one song to its library track. True when a link was made."""
    if item.kind != "song" or item.navidrome_id:
        return False
    track = navidrome.find(item.title, item.artist)
    if track is None:
        return False
    item.navidrome_id = track.id
    if not item.year and track.year:
        item.year = track.year
    return True


def link_items(db: Session, navidrome: Navidrome) -> int:
    """Link every unlinked song that is in the library. Returns how many were linked."""
    items = db.scalars(select(Item).where(Item.kind == "song", Item.navidrome_id.is_(None)))
    linked = 0
    for item in list(items):
        if link_item(item, navidrome):
            linked += 1
    db.commit()
    return linked


def linked_ids(db: Session, track_ids: list[str]) -> dict[str, int]:
    """Navidrome id → Woodshed item id, for the tracks already in Woodshed."""
    if not track_ids:
        return {}
    rows = db.execute(select(Item.navidrome_id, Item.id).where(Item.navidrome_id.in_(track_ids)))
    return {str(nid): int(iid) for nid, iid in rows}


def add_track(db: Session, track: Track) -> Item:
    """The Woodshed song for *track*, created if it isn't there yet."""
    existing = db.scalar(select(Item).where(Item.navidrome_id == track.id))
    if existing is not None:
        return existing
    item = Item(
        kind="song",
        title=clean_title(track.title)[:200] or "Untitled",
        artist=track.artist or None,
        year=track.year,
        navidrome_id=track.id,
    )
    db.add(item)
    db.commit()
    return item


IMPORTED_UNTIL = "music_imported_until"  # Setting key: newest album "created" imported


def import_tracks(db: Session, tracks: list[Track]) -> int:
    """Make library tracks Woodshed songs. Returns how many songs were added.

    Rough mixes, demos, live and other takes are skipped; a song Woodshed already has
    (same title and artist) gets linked instead of added twice.
    """
    songs = list(db.scalars(select(Item).where(Item.kind == "song")))
    have = {(norm(i.title), norm(i.artist)): i for i in songs}
    linked = {i.navidrome_id for i in songs if i.navidrome_id}
    added = 0
    for track in tracks:
        if not track.id or track.id in linked or is_alternate(track.title):
            continue
        key = (norm(track.title), norm(track.artist))
        existing = have.get(key)
        if existing is not None:
            if not existing.navidrome_id:
                existing.navidrome_id = track.id
                existing.year = existing.year or track.year
                linked.add(track.id)
            continue
        have[key] = add_track(db, track)
        linked.add(track.id)
        added += 1
    db.commit()
    return added


def import_new_albums(db: Session, navidrome: Navidrome, page: int = 50) -> int:
    """Import the tracks of albums added to Navidrome since the last import.

    The first run imports the whole library. Songs deleted in Woodshed stay deleted:
    only albums newer than the last one imported are looked at.
    """
    setting = db.get(Setting, IMPORTED_UNTIL)
    since = (setting.value if setting else None) or ""
    newest, added, offset = since, 0, 0
    while True:
        albums = navidrome.newest_albums(size=page, offset=offset)
        fresh = [a for a in albums if str(a.get("created") or "") > since]
        for album in fresh:
            added += import_tracks(db, navidrome.album_tracks(str(album.get("id"))))
            newest = max(newest, str(album.get("created") or ""))
        if len(fresh) < len(albums) or len(albums) < page:
            break
        offset += page
    if newest != since:
        if setting is None:
            db.add(Setting(key=IMPORTED_UNTIL, value=newest))
        else:
            setting.value = newest
        db.commit()
    return added


def start_sync(
    sessionmaker: Callable[[], Session],
    navidrome: Navidrome,
    minutes: int,
    import_albums: bool = True,
) -> threading.Event:
    """Link (and import new albums) now and then every *minutes*. Set the event to stop."""
    stop = threading.Event()

    def loop() -> None:
        while not stop.is_set():
            try:
                with sessionmaker() as db:
                    n = link_items(db, navidrome)
                    added = import_new_albums(db, navidrome) if import_albums else 0
                if n or added:
                    log.info("music sync: linked %d, added %d song(s)", n, added)
            except MusicUnavailable as exc:
                log.warning("music sync: %s", exc)
            except Exception:  # keep the thread alive whatever happens
                log.exception("music sync failed")
            stop.wait(minutes * 60)

    threading.Thread(target=loop, name="music-sync", daemon=True).start()
    return stop
