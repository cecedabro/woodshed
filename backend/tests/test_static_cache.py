"""Static files are re-checked by the browser on every use, so a deploy reaches phones at once."""

from fastapi.testclient import TestClient

from app.templating import asset


def test_static_files_must_be_revalidated(anon_client: TestClient) -> None:
    resp = anon_client.get("/static/css/tokens.css")
    assert resp.status_code == 200
    assert resp.headers["cache-control"] == "no-cache"
    assert resp.headers.get("etag")


def test_unchanged_static_file_gives_304(anon_client: TestClient) -> None:
    etag = anon_client.get("/static/css/tokens.css").headers["etag"]
    again = anon_client.get("/static/css/tokens.css", headers={"If-None-Match": etag})
    assert again.status_code == 304
    assert again.headers["cache-control"] == "no-cache"


def test_versioned_url_is_kept_for_good(anon_client: TestClient) -> None:
    url = asset("css/tokens.css")
    assert url.startswith("/static/css/tokens.css?v=")
    resp = anon_client.get(url)
    assert resp.status_code == 200 and "immutable" in resp.headers["cache-control"]


def test_old_or_wrong_version_is_not_kept(anon_client: TestClient) -> None:
    # During a rollout an old pod may answer for a new page: that must not stick.
    resp = anon_client.get("/static/css/tokens.css?v=000000000000")
    assert resp.headers["cache-control"] == "no-cache"


def test_asset_outside_static_has_no_version() -> None:
    assert asset("../config.py") == "/static/../config.py"
    assert asset("css/nope.css") == "/static/css/nope.css"
