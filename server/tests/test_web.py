"""La app web: server/web/ es copia exacta de panel/ (salvo el SDK web) y servirla no
cambia nada de la API, de Retell ni del MCP."""

import filecmp
from pathlib import Path

import pytest

from tests.conftest import TEST_CODE

ROOT = Path(__file__).resolve().parents[2]
PANEL, WEB = ROOT / "panel", ROOT / "server" / "web"
COPIED = ("index.html", "css", "js", "fonts", "assets")


def _files(base: Path, item: str) -> set[str]:
    target = base / item
    if target.is_file():
        return {item}
    return {str(p.relative_to(base)) for p in target.rglob("*") if p.is_file()}


@pytest.mark.parametrize("item", COPIED)
def test_web_es_copia_exacta_del_panel(item):
    panel, web = _files(PANEL, item), _files(WEB, item)
    assert panel == web, "Corre bash scripts/sync-web.sh"
    different = [f for f in panel if not filecmp.cmp(PANEL / f, WEB / f, shallow=False)]
    assert not different, f"Corre bash scripts/sync-web.sh ({different[:3]})"


async def test_sirve_la_app_web_sin_cache(client):
    r = await client.get("/")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert r.headers["cache-control"] == "no-cache"
    r = await client.get("/__deska/sdk.js")
    assert r.status_code == 200 and "host: 'web'" in r.text
    r = await client.get("/js/app.js")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-cache"
    assert (await client.get("/css/app.css")).status_code == 200
    assert (await client.get("/fonts/fonts.css")).status_code == 200


async def test_la_api_sigue_igual(client):
    assert (await client.get("/health")).json()["ok"] is True
    assert (await client.get("/v1/me")).status_code == 401
    assert (await client.get("/v1/me", headers={"X-Access-Code": TEST_CODE})).status_code == 200
    r = await client.post("/retell/webhook", content=b"{}")
    assert r.status_code == 401
    assert (await client.post("/mcp", json={})).status_code == 401  # pide código, como antes
    r = await client.get("/no-existe")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
