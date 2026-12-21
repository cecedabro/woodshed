"""Service worker route (SPEC 10.3, docs/frontend.md §pwa).

Routes: GET /sw.js — serves the SW file with the correct headers and open
without login (SPEC 2.3).
"""

from fastapi.testclient import TestClient


def test_sw_anonymous(anon_client: TestClient) -> None:
    """Anonymous GET /sw.js returns 200 with required headers and body."""
    resp = anon_client.get("/sw.js")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/javascript")
    assert resp.headers["service-worker-allowed"] == "/"
    assert resp.headers["cache-control"] == "no-cache"
    body = resp.text
    assert "woodshed-static-v1" in body
    assert "/static/" in body


def test_sw_logged_in(client: TestClient) -> None:
    """Logged-in GET /sw.js returns the same 200 response."""
    resp = client.get("/sw.js")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/javascript")
    assert resp.headers["service-worker-allowed"] == "/"
    assert resp.headers["cache-control"] == "no-cache"
    body = resp.text
    assert "woodshed-static-v1" in body
    assert "/static/" in body
