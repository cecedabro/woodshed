"""Which service a song link points to (SPEC 17.4, docs/backend.md §tools)."""

SERVICES: dict[str, str] = {
    "spotify.com": "Spotify",
    "spotify.link": "Spotify",
    "youtube.com": "YouTube",
    "youtu.be": "YouTube",
    "bandcamp.com": "Bandcamp",
    "soundcloud.com": "SoundCloud",
    "musicbrainz.org": "MusicBrainz",
}


def link_service(url: str | None) -> str | None:
    """Return the service name for *url*, or None (L20).

    Steps: 1. None or empty -> None. 2. urllib.parse.urlsplit; scheme (lower-cased) must be
    http or https. 3. host = hostname (already lower-cased by urlsplit). 4. for each domain in
    SERVICES: host == domain or host.endswith("." + domain) -> that name. 5. else None.
    """
    raise NotImplementedError("L20")
