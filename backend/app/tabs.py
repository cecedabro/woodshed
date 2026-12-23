"""Matching tab files to songs (SPEC 20). Files come from the user; nothing is downloaded."""

import re
import struct
import urllib.parse
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass
from html import unescape
from pathlib import PurePath
from typing import BinaryIO

from app.models import Item
from app.music import is_alternate, norm

MAX_SCORE_BYTES = 20 * 1024 * 1024  # an unpacked .gp score; more than that is not a real one
_DASH = re.compile(r"\s+[-–—]\s+|(?<=\w)[-–—](?=\w)")
_NUMBER = re.compile(r"\d{1,3}\.?")
# "Black Dog (ver 3 by someone)", "Black Dog ver 3", "Black Dog tab"
_VERSION = re.compile(r"\s*[\(\[]?\bver(sion)?\.?\s*\d+.*$|\s+(guitar\s+)?tabs?$", re.I)


@dataclass(frozen=True)
class Guess:
    title: str
    artist: str | None = None


def _gp_strings(head: bytes) -> list[str]:
    """Title, subtitle and artist from a Guitar Pro 3–5 header.

    A 1-byte length and 30 bytes of version text, then strings stored as a 4-byte size,
    a 1-byte length and the characters (Windows-1252).
    """
    if len(head) < 31 or not head[1 : 1 + head[0]].startswith(b"FICHIER GUITAR PRO"):
        return []
    out: list[str] = []
    pos = 31
    for _ in range(3):
        if pos + 5 > len(head):
            return []
        size: int = struct.unpack_from("<i", head, pos)[0]
        length = head[pos + 4]
        if not 1 <= size <= 1000 or length > size - 1:
            return []
        start = pos + 5
        out.append(head[start : start + length].decode("cp1252", "replace").strip())
        pos += 4 + size
    return out


def _gpif_text(xml: str, tag: str) -> str:
    match = re.search(rf"<{tag}>(.*?)</{tag}>", xml, re.S)
    if not match:
        return ""
    text = match.group(1).strip()
    cdata = re.fullmatch(r"<!\[CDATA\[(.*?)\]\]>", text, re.S)
    return (cdata.group(1) if cdata else unescape(text)).strip()


def read_guess(filename: str, file: BinaryIO) -> Guess | None:
    """Title and artist written in a Guitar Pro file, or None. Leaves *file* at its start."""
    ext = PurePath(filename).suffix.lower()
    title = artist = ""
    try:
        if ext in (".gp3", ".gp4", ".gp5"):
            strings = _gp_strings(file.read(4096))
            if strings:
                title, _, artist = strings
        elif ext == ".gp":
            with zipfile.ZipFile(file) as archive, archive.open("Content/score.gpif") as score:
                xml = score.read(MAX_SCORE_BYTES).decode("utf-8", "replace")
            title, artist = _gpif_text(xml, "Title"), _gpif_text(xml, "Artist")
    except (zipfile.BadZipFile, KeyError, OSError, NotImplementedError, RuntimeError):
        pass
    finally:
        file.seek(0)
    return Guess(title, artist or None) if title else None


def _stem(filename: str) -> str:
    stem = PurePath(filename.replace("\\", "/")).name
    stem = PurePath(stem).stem.replace("_", " ")
    return _VERSION.sub("", stem).strip()


def filename_guesses(filename: str) -> list[Guess]:
    """What a file name may mean: "Artist - Title", "Title - Artist" or just "Title"."""
    stem = _stem(filename)
    guesses = [Guess(stem)]
    parts = [p.strip() for p in _DASH.split(stem)]
    parts = [p for p in parts if p and not _NUMBER.fullmatch(p)]
    if len(parts) == 1:
        guesses.append(Guess(parts[0]))
    for i in range(1, len(parts)):
        left, right = " ".join(parts[:i]), " ".join(parts[i:])
        guesses += [Guess(right, left), Guess(left, right)]
    return guesses


def _same_artist(a: str | None, b: str | None) -> bool:
    x, y = norm(a), norm(b)
    return bool(x) and bool(y) and (x in y or y in x)


def match_song(filename: str, inside: Guess | None, songs: Iterable[Item]) -> Item | None:
    """The one song a tab file belongs to, or None when nothing or too much fits."""
    pool = [s for s in songs if s.kind == "song"]
    guesses = ([inside] if inside else []) + filename_guesses(filename)
    for guess in guesses:
        title = norm(guess.title)
        if not title:
            continue
        hits = [s for s in pool if norm(s.title) == title]
        if guess.artist:
            hits = [s for s in hits if not s.artist or _same_artist(guess.artist, s.artist)]
        elif len({norm(s.artist) for s in hits}) > 1:
            continue  # two artists' songs with this title: don't guess
        if hits:
            return min(hits, key=lambda s: (is_alternate(s.title), s.id))
    # "Led Zeppelin Black Dog": artist and title without anything between them.
    words = norm(re.sub(r"[-–—]", " ", _stem(filename)))
    for s in pool:
        title, artist = norm(s.title), norm(s.artist)
        if title and artist and words in (f"{artist} {title}", f"{title} {artist}"):
            return s
    return None


def find_tab_url(title: str, artist: str | None) -> str:
    """A Songsterr search for the user to open; Woodshed itself never fetches from it."""
    query = " ".join(p for p in (artist, title) if p)
    return "https://www.songsterr.com/?" + urllib.parse.urlencode({"pattern": query})
