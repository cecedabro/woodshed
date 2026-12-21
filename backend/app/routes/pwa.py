"""Web app manifest and service worker (SPEC 10.3, docs/frontend.md §pwa).

Routes: GET /manifest.webmanifest, GET /sw.js
Both are open without login (SPEC 2.3) so the browser can fetch them.
"""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse, Response

router = APIRouter()

THEME_COLOUR = "#241e18"  # --c-bar, same as the theme-color meta tag in base.html
BACKGROUND_COLOUR = "#1b1714"  # --c-bg

MANIFEST = {
    "name": "Woodshed",
    "short_name": "Woodshed",
    "description": "Guitar practice organiser",
    "start_url": "/",
    "scope": "/",
    "display": "standalone",
    "theme_color": THEME_COLOUR,
    "background_color": BACKGROUND_COLOUR,
    "icons": [
        {
            "src": f"/static/icons/icon-{size}.png",
            "sizes": f"{size}x{size}",
            "type": "image/png",
            "purpose": purpose,
        }
        for size in (192, 512)
        for purpose in ("any", "maskable")
    ],
}

_SW_PATH = Path(__file__).resolve().parents[1] / "static" / "sw.js"
_SW_BYTES = _SW_PATH.read_bytes()


@router.get("/manifest.webmanifest")
def get_manifest() -> JSONResponse:
    return JSONResponse(MANIFEST, media_type="application/manifest+json")


@router.get("/sw.js")
def get_sw() -> Response:
    return Response(
        content=_SW_BYTES,
        media_type="text/javascript",
        headers={
            "Service-Worker-Allowed": "/",
            "Cache-Control": "no-cache",
        },
    )
