"""Tool pages: scales, jam tracks, listen and practising by ear (SPEC 15–18).

Routes: GET /scales, GET /jam, GET /listen, GET /items/{id}/ear/{attachment_id}
"""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import select

from app.models import Attachment, Item
from app.routes.tuner import _get_tuner_a4
from app.templating import env, get_theme
from app.tools import (
    EAR_RATES,
    JAM_STYLES,
    PROGRESSIONS,
    ROOTS,
    SCALES,
    parse_scale_params,
    scale_notes,
)

router = APIRouter()


def _page(request: Request, template: str, **context: object) -> HTMLResponse:
    return HTMLResponse(env.get_template(template).render(theme=get_theme(request.app), **context))


@router.get("/scales", response_model=None)
def get_scales(request: Request, root: str | None = None, scale: str | None = None) -> HTMLResponse:
    root, scale = parse_scale_params(root, scale)
    return _page(
        request,
        "scales.html",
        active="tuner",
        roots=ROOTS,
        scales=SCALES,
        root=root,
        scale=scale,
        notes=" ".join(scale_notes(root, scale)),
    )


@router.get("/jam", response_model=None)
def get_jam(request: Request) -> HTMLResponse:
    return _page(
        request,
        "jam.html",
        active="tuner",
        roots=ROOTS,
        progressions=PROGRESSIONS,
        styles=JAM_STYLES,
    )


@router.get("/listen", response_model=None)
def get_listen(request: Request, root: str | None = None, scale: str | None = None) -> HTMLResponse:
    root, scale = parse_scale_params(root, scale)
    with request.app.state.sessionmaker() as db:
        a4 = _get_tuner_a4(db)
    return _page(
        request,
        "listen.html",
        active="tuner",
        roots=ROOTS,
        scales=SCALES,
        root=root,
        scale=scale,
        a4=a4,
    )


@router.get("/items/{item_id}/ear/{attachment_id}", response_model=None)
def get_ear(request: Request, item_id: int, attachment_id: int) -> HTMLResponse:
    with request.app.state.sessionmaker() as db:
        item = db.get(Item, item_id)
        att = db.scalar(
            select(Attachment).where(Attachment.id == attachment_id, Attachment.item_id == item_id)
        )
        if item is None or att is None or att.kind != "audio":
            raise HTTPException(status_code=404, detail="Not found")
        db.expunge_all()
    rates = [(rate, f"{round(rate * 100)}\u00a0%") for rate in EAR_RATES]  # no wrap
    return _page(
        request,
        "items_ear.html",
        active="library",
        item=item,
        ear_key=str(att.id),
        ear_label=att.label or att.filename,
        ear_src=f"/media/attachment/{att.id}",
        rates=rates,
    )
