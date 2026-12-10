"""Acceso por código y CORS para los paneles de Deska (que mandan `Origin: null`)."""

from tests.conftest import TEST_CODE


async def test_health_sin_codigo(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


async def test_sin_codigo_401(client):
    r = await client.get("/v1/me")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


async def test_codigo_invalido_401(client):
    r = await client.get("/v1/me", headers={"X-Access-Code": "no-existe"})
    assert r.status_code == 401


async def test_codigo_valido_200(client):
    r = await client.get("/v1/me", headers={"X-Access-Code": TEST_CODE})
    assert r.status_code == 200
    assert r.json()["label"] == "prueba"
    assert r.json()["safe_mode"] is True


async def test_cors_preflight_origin_null(client):
    r = await client.options(
        "/v1/me",
        headers={
            "Origin": "null",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "x-access-code",
        },
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "*"
    assert "x-access-code" in r.headers["access-control-allow-headers"].lower()


async def test_cors_en_respuesta_normal(client):
    r = await client.get("/v1/me", headers={"Origin": "null", "X-Access-Code": TEST_CODE})
    assert r.headers["access-control-allow-origin"] == "*"
