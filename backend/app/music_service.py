"""Keeping Woodshed's library and the music library in step (SPEC 19).

- link_items: songs in Woodshed get the id of their track in Navidrome (title + artist match).
- add_track: a Navidrome track becomes a Woodshed song (or opens the one already linked).
- start_sync: link_items every MUSIC_SYNC_MINUTES in a background thread.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Item
from app.music import MusicUnavailable, Navidrome, Track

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
        title=track.title[:200] or "Untitled",
        artist=track.artist or None,
        year=track.year,
        navidrome_id=track.id,
    )
    db.add(item)
    db.commit()
    return item


def start_sync(
    sessionmaker: Callable[[], Session], navidrome: Navidrome, minutes: int
) -> threading.Event:
    """Run link_items now and then every *minutes*. Set the returned event to stop."""
    stop = threading.Event()

    def loop() -> None:
        while not stop.is_set():
            try:
                with sessionmaker() as db:
                    n = link_items(db, navidrome)
                if n:
                    log.info("music sync: linked %d item(s)", n)
            except MusicUnavailable as exc:
                log.warning("music sync: %s", exc)
            except Exception:  # keep the thread alive whatever happens
                log.exception("music sync failed")
            stop.wait(minutes * 60)

    threading.Thread(target=loop, name="music-sync", daemon=True).start()
    return stop
