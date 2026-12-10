"""Configuración común de las pruebas: Postgres local de la sesión y cliente HTTP.

Las pruebas nunca tocan Neon: usan TEST_DATABASE_URL (por omisión el Postgres local
que deja listo scripts/cloud-start.sh). La app corre en el mismo loop de pytest.
"""

import os

import psycopg
import pytest
from httpx import ASGITransport, AsyncClient

from app.config import LOCAL_TEST_DATABASE_URL

TEST_CODE = "codigo-de-prueba-1234"
OTHER_CODE = "otro-codigo-de-prueba-5678"
TEST_PHONE = "+523311112222"

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", LOCAL_TEST_DATABASE_URL)
os.environ["ACCESS_CODES"] = f"prueba:{TEST_CODE},otro:{OTHER_CODE}"
os.environ["TEST_PHONE_NUMBERS"] = TEST_PHONE
os.environ["ALLOWED_DEMO_NUMBERS"] = "+523311113333,+523311114444"
os.environ["DEMO_SAFE_MODE"] = "true"
os.environ["FUNCTIONS_SECRET"] = "secreto-de-funciones"
os.environ["RETELL_API_KEY"] = ""
os.environ["CALLING_HOURS"] = "00:00-23:59"

from app.main import app  # noqa: E402  (después de fijar el entorno)
from tests.fakes import FakeReader, FakeVoice  # noqa: E402


@pytest.fixture(scope="session")
async def started_app():
    # Base limpia en cada corrida: el esquema se vuelve a aplicar al arrancar la app.
    async with await psycopg.AsyncConnection.connect(
        os.environ["DATABASE_URL"], autocommit=True
    ) as conn:
        await conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    async with app.router.lifespan_context(app):
        app.state.reader = FakeReader()
        app.state.voice = FakeVoice()
        yield app


@pytest.fixture
async def client(started_app):
    transport = ASGITransport(app=started_app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
