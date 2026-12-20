"""Takes: upload (SPEC 8.2), list actions and compare (SPEC 8.3, 8.4).

Endpoints:
    POST /api/items/{id}/takes               — record a take
    POST /items/{id}/takes/{tid}/note        — save the one-line note (HTMX, returns the row)
    POST /items/{id}/takes/{tid}/_delete     — delete the take and its file
    GET  /items/{id}/compare?a=&b=           — two takes side by side, older left
"""

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.media import TooLarge, delete_file, save_upload
from app.models import Item, Take
from app.templating import env, get_theme

router = APIRouter()


# ---------------------------------------------------------------------------
# Magic-byte sniffing
# ---------------------------------------------------------------------------

WEBM_BYTES = b"\x1a\x45\xdf\xa3"
FTYP_BYTES = b"ftyp"
OGGS_BYTES = b"OggS"


def sniff_audio(first_bytes: bytes) -> str | None:
    """Return ``"webm"`` | ``"mp4"`` | ``"ogg"`` | ``None`` by magic bytes."""
    if first_bytes[:4] == WEBM_BYTES:
        return "webm"

    # MP4: "ftyp" box at byte offset 4
    if first_bytes[4:8] == FTYP_BYTES and first_bytes[:4] != WEBM_BYTES:
        return "mp4"

    # Ogg: pages begin with "OggS"
    if first_bytes[:4] == OGGS_BYTES:
        return "ogg"

    return None


_CONTENT_TYPE_MAP: dict[str, str] = {
    "webm": "audio/webm",
    "mp4": "audio/mp4",
    "ogg": "audio/ogg",
}


# ---------------------------------------------------------------------------
# POST /api/items/{id}/takes
# ---------------------------------------------------------------------------


@router.post("/api/items/{item_id}/takes", status_code=201)
async def create_take(
    item_id: int,
    request: Request,
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
    duration_seconds: int = Form(),
    bpm: int | None = Form(default=None),
    session_block_id: int | None = Form(default=None),
) -> dict[str, Any]:
    """Upload a take audio file for an item (SPEC 8.2).

    Returns 201 on success.
    """
    settings = request.app.state.settings
    # --- 1. Size gate ---
    if file.size is not None and file.size > settings.MAX_TAKE_BYTES:
        raise HTTPException(status_code=413, detail="File too large")

    # --- 2. Duration ---
    if duration_seconds < 1 or duration_seconds > 600:
        raise HTTPException(status_code=422, detail="duration_seconds must be 1-600")

    # --- 3. Magic bytes + extension check ---
    # Seek synchronously on the underlying file object
    file.file.seek(0)
    first_bytes = file.file.read(8)
    sniffed = sniff_audio(first_bytes)

    if sniffed is None:
        raise HTTPException(
            status_code=415,
            detail="Unsupported or corrupt audio format",
        )

    # Check that the file extension matches the sniffed format
    if file.filename is None:
        raise HTTPException(status_code=415, detail="File has no filename")

    ext = Path(file.filename).suffix.lstrip(".")
    if ext != sniffed:
        raise HTTPException(
            status_code=415,
            detail="File format does not match extension",
        )

    # Reset to beginning before save_upload reads the full file
    file.file.seek(0)

    # --- 4. Persist ---
    try:
        stored_name, size = save_upload(file, "takes", settings.MAX_TAKE_BYTES, settings.MEDIA_DIR)
    except TooLarge as e:
        raise HTTPException(status_code=413, detail="File too large") from e

    take = Take(
        item_id=item_id,
        session_block_id=session_block_id,
        stored_name=stored_name,
        content_type=_CONTENT_TYPE_MAP[sniffed],
        size_bytes=size,
        duration_seconds=duration_seconds,
        bpm=bpm,
    )
    db.add(take)
    db.commit()
    db.refresh(take)

    return {
        "id": take.id,
        "item_id": take.item_id,
        "stored_name": take.stored_name,
        "content_type": take.content_type,
        "size_bytes": take.size_bytes,
        "duration_seconds": take.duration_seconds,
        "bpm": take.bpm,
        "recorded_at": take.recorded_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# Take list actions (SPEC 8.3)
# ---------------------------------------------------------------------------

NOTE_MAX = 200


def _get_take(db: Session, item_id: int, take_id: int) -> Take:
    take = db.scalar(select(Take).where(Take.id == take_id, Take.item_id == item_id))
    if take is None:
        raise HTTPException(status_code=404, detail="Take not found")
    return take


@router.post("/items/{item_id}/takes/{take_id}/note", response_model=None)
def save_take_note(
    request: Request,
    item_id: int,
    take_id: int,
    note: str = Form(default=""),
    db: Session = Depends(get_db),
) -> HTMLResponse | RedirectResponse:
    """Save a one-line note (newlines collapsed, 200 chars max); returns the updated row."""
    take = _get_take(db, item_id, take_id)
    take.note = " ".join(note.split())[:NOTE_MAX]
    db.commit()
    db.refresh(take)
    if request.headers.get("HX-Request") != "true":
        return RedirectResponse(f"/items/{item_id}", status_code=303)
    return HTMLResponse(env.get_template("partials/take_row.html").render(take=take))


@router.post("/items/{item_id}/takes/{take_id}/_delete", response_model=None)
def delete_take(
    request: Request,
    item_id: int,
    take_id: int,
    db: Session = Depends(get_db),
) -> HTMLResponse | RedirectResponse:
    """Delete the take row and its audio file."""
    take = _get_take(db, item_id, take_id)
    stored_name = take.stored_name
    db.delete(take)
    db.commit()
    delete_file(request.app.state.settings.MEDIA_DIR, "takes", stored_name)
    if request.headers.get("HX-Request") != "true":
        return RedirectResponse(f"/items/{item_id}", status_code=303)
    return HTMLResponse("")


# ---------------------------------------------------------------------------
# Compare (SPEC 8.4)
# ---------------------------------------------------------------------------


@router.get("/items/{item_id}/compare", response_model=None)
def compare_takes(request: Request, item_id: int, a: int, b: int) -> HTMLResponse:
    """Show two takes of one item side by side, the older one on the left."""
    with request.app.state.sessionmaker() as db:
        item = db.scalar(select(Item).where(Item.id == item_id))
        if item is None:
            raise HTTPException(status_code=404, detail="Item not found")
        first = _get_take(db, item_id, a)
        second = _get_take(db, item_id, b)
        left, right = sorted((first, second), key=lambda t: (t.recorded_at, t.id))
        db.expunge_all()
    return HTMLResponse(
        env.get_template("takes_compare.html").render(
            item=item,
            left=left,
            right=right,
            active="items",
            theme=get_theme(request.app),
        )
    )
