"""The built dashboard and the extension zip are served from the same port as the API."""
import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

from static_files import mount_frontend


@pytest.fixture
def site(tmp_path):
    dist = tmp_path / "dashboard"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>LeeView</html>")
    (dist / "assets" / "app.js").write_text("console.log(1)")
    zip_path = tmp_path / "leeview-extension.zip"
    zip_path.write_bytes(b"PK\x03\x04zip")
    (tmp_path / "secret.txt").write_text("outside")
    return dist, zip_path


def make_app(dashboard_dir, extension_zip):
    app = FastAPI()
    api = APIRouter(prefix="/api")

    @api.get("/health")
    def health():
        return {"status": "ok"}

    app.include_router(api)
    mount_frontend(app, str(dashboard_dir), str(extension_zip))
    return TestClient(app)


def test_spa_fallback_serves_index_for_deep_link(site):
    client = make_app(*site)
    for path in ("/", "/session/abc", "/profile"):
        res = client.get(path)
        assert res.status_code == 200
        assert "LeeView" in res.text


def test_assets_served(site):
    res = make_app(*site).get("/assets/app.js")
    assert res.status_code == 200
    assert res.text == "console.log(1)"


def test_extension_zip_served(site):
    res = make_app(*site).get("/extension.zip")
    assert res.status_code == 200
    assert res.content.startswith(b"PK")
    assert "leeview-extension.zip" in res.headers["content-disposition"]


def test_api_routes_win_and_unknown_api_is_json_404(site):
    client = make_app(*site)
    assert client.get("/api/health").json() == {"status": "ok"}
    res = client.get("/api/nope")
    assert res.status_code == 404
    assert res.headers["content-type"].startswith("application/json")


def test_no_path_escape(site):
    res = make_app(*site).get("/..%2Fsecret.txt")
    assert "outside" not in res.text


def test_missing_frontend_is_a_no_op(tmp_path):
    client = make_app(tmp_path / "absent", tmp_path / "absent.zip")
    assert client.get("/api/health").status_code == 200
    assert client.get("/").status_code == 404
    assert client.get("/extension.zip").status_code == 404
