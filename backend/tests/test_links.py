"""Tests for link_service (L20)."""

import pytest

from app.links import link_service


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://open.spotify.com/track/abc", "Spotify"),
        ("https://spotify.link/xyz", "Spotify"),
        ("https://www.youtube.com/watch?v=1", "YouTube"),
        ("https://youtu.be/1", "YouTube"),
        ("https://music.youtube.com/watch?v=1", "YouTube"),
        ("https://artist.bandcamp.com/track/x", "Bandcamp"),
        ("https://soundcloud.com/a/b", "SoundCloud"),
        ("https://musicbrainz.org/recording/1", "MusicBrainz"),
        ("HTTPS://OPEN.SPOTIFY.COM/x", "Spotify"),
        ("https://notspotify.com/x", None),
        ("https://spotify.com.evil.example/x", None),
        ("https://example.com", None),
        ("ftp://open.spotify.com/x", None),
        ("", None),
        ("not a url", None),
        (None, None),
    ],
)
def test_link_service(url, expected):
    assert link_service(url) == expected
