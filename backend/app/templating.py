"""Jinja2 environment and template filters (SPEC 10.1)."""

import hashlib
import urllib.parse
from datetime import datetime
from functools import lru_cache
from html import escape
from pathlib import Path

from fastapi import FastAPI
from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.clock import LOCAL_TZ
from app.links import link_service
from app.tabs import find_tab_url
from app.tools import TOOLS

TEMPLATES_DIR = Path(__file__).resolve().parents[0] / "templates"

STATIC_DIR = Path(__file__).resolve().parents[0] / "static"


@lru_cache(maxsize=256)
def _digest(path: Path, _mtime: float) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def asset_version(name: str) -> str | None:
    """A short hash of a static file's content, or None when there is no such file."""
    path = (STATIC_DIR / name).resolve()
    if not path.is_relative_to(STATIC_DIR) or not path.is_file():
        return None
    return _digest(path, path.stat().st_mtime)


def asset(name: str) -> str:
    """URL of a static file that changes with its content, so browsers can keep it for good.

    Not for ES modules: their `import "./x.js"` has no version, so those stay revalidated.
    """
    version = asset_version(name)
    return f"/static/{name}?v={version}" if version else f"/static/{name}"


env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=True,
    enable_async=False,
)
env.globals["asset"] = asset
env.globals["enumerate"] = enumerate
env.globals["TOOLS"] = TOOLS
env.globals["zip"] = zip
env.filters["url_host"] = lambda url: urllib.parse.urlsplit(url).hostname or url
env.globals["link_service"] = link_service
env.globals["find_tab_url"] = find_tab_url


def get_theme(app: FastAPI) -> str:
    """Return the current theme setting ('amp', 'flat', or 'daylight').

    Defaults to ``'amp'`` when the database is unavailable or the setting
    is missing (SPEC 12.3).
    """
    try:
        with app.state.sessionmaker() as db:
            try:
                row = db.execute(
                    text("SELECT value FROM setting WHERE key = 'theme'")
                ).scalar_one_or_none()
            finally:
                db.close()
        return row if row else "amp"
    except SQLAlchemyError:
        return "amp"


def local_time(dt: datetime) -> str:
    """Render a datetime in Europe/Amsterdam as 'Tue 3 Nov, 19:05'.

    If *dt* is naive, assume it is already local time.
    """
    local = dt.astimezone(LOCAL_TZ) if dt.tzinfo is not None else dt

    day_abbr = local.strftime("%a")
    day = local.day
    mon = local.strftime("%b")
    hour = local.strftime("%H")
    minute = local.strftime("%M")
    return f"{day_abbr} {day} {mon}, {hour}:{minute}"


env.filters["local_time"] = local_time


def mmss(seconds: int) -> str:
    """Render a duration in seconds as 'm:ss' (65 -> '1:05')."""
    minutes, secs = divmod(max(int(seconds), 0), 60)
    return f"{minutes}:{secs:02d}"


env.filters["mmss"] = mmss


def notes_br(text: str) -> str:
    """Escape HTML then convert newlines to <br> tags.

    Returns a Markup object so Jinja2 does not double-escape.
    """
    escaped = escape(text, quote=True)
    return Markup(escaped.replace("\n", "<br>"))  # nosec: B704 — input is escaped above


env.filters["notes_br"] = notes_br
