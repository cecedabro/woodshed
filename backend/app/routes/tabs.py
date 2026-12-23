"""Tabs page (SPEC 20): add many tab files at once, each to the song it belongs to.

Routes:
  GET  /tabs           the import form and the songs that have no tab yet
  POST /tabs/import    match the files to songs, attach them and say what happened
"""

from dataclasses import dataclass

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.media import TooLarge, kind_for_filename, save_upload
from app.models import Attachment, Item
from app.tabs import match_song, read_guess
from app.templating import env, get_theme

router = APIRouter()


@dataclass(frozen=True)
class Result:
    filename: str
    text: str
    item_id: int | None = None


def _songs(db: Session) -> list[Item]:
    query = select(Item).where(Item.kind == "song").options(selectinload(Item.attachments))
    return list(db.scalars(query.order_by(Item.artist, Item.title)))


def _has_tab(item: Item) -> bool:
    return any(a.kind in ("tab", "pdf") for a in item.attachments)


def _render(request: Request, db: Session, results: list[Result] | None = None) -> HTMLResponse:
    songs = _songs(db)
    missing = [s for s in songs if not _has_tab(s)]
    page = env.get_template("tabs.html").render(
        theme=get_theme(request.app),
        active="library",
        missing=missing,
        total=len(songs),
        results=results,
    )
    return HTMLResponse(page)


@router.get("/tabs", response_model=None)
def get_tabs(request: Request) -> HTMLResponse:
    with request.app.state.sessionmaker() as db:
        return _render(request, db)


def _import(request: Request, db: Session, songs: list[Item], upload: UploadFile) -> Result:
    settings = request.app.state.settings
    name = upload.filename or ""
    kind = kind_for_filename(name)
    if kind not in ("tab", "pdf"):
        return Result(name, "Not a tab file")
    item = match_song(name, read_guess(name, upload.file), songs)
    if item is None:
        return Result(name, "No matching song")
    try:
        stored_name, size = save_upload(
            upload, "attachments", settings.MAX_ATTACHMENT_BYTES, settings.MEDIA_DIR
        )
    except TooLarge:
        return Result(name, "Too large", item.id)
    if any(a.filename == name and a.size_bytes == size for a in item.attachments):
        (settings.MEDIA_DIR / "attachments" / stored_name).unlink(missing_ok=True)
        return Result(name, f"Already on {item.title}", item.id)
    item.attachments.append(
        Attachment(
            filename=name,
            stored_name=stored_name,
            kind=kind,
            label="",
            content_type=upload.content_type or "",
            size_bytes=size,
        )
    )
    db.commit()
    return Result(name, f"Added to {item.title}", item.id)


@router.post("/tabs/import", response_model=None)
def post_tabs_import(
    request: Request,
    files: list[UploadFile] = File(default=[]),  # noqa: B008
) -> HTMLResponse:
    with request.app.state.sessionmaker() as db:
        songs = _songs(db)
        results = [_import(request, db, songs, f) for f in files if f.filename]
        return _render(request, db, results)
