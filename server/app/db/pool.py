"""Conexión a Postgres (psycopg 3, asíncrono) y aplicación del esquema al arrancar.

Un solo pool para todo el proceso. Las filas salen como diccionarios para que
`repo.py` no dependa del orden de las columnas.
"""

from pathlib import Path

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

_SCHEMA = Path(__file__).with_name("schema.sql")
_pool: AsyncConnectionPool | None = None


async def open_pool(database_url: str) -> AsyncConnectionPool:
    global _pool
    if _pool is None:
        _pool = AsyncConnectionPool(
            database_url,
            min_size=1,
            max_size=10,
            kwargs={"row_factory": dict_row, "autocommit": True},
            open=False,
        )
        await _pool.open(wait=True, timeout=30)
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def get_pool() -> AsyncConnectionPool:
    if _pool is None:
        raise RuntimeError("El pool de la base de datos no está abierto")
    return _pool


async def apply_schema(pool: AsyncConnectionPool) -> None:
    """Aplica schema.sql. Un candado evita que dos arranques lo apliquen a la vez."""
    async with pool.connection() as conn, conn.transaction():
        await conn.execute("SELECT pg_advisory_xact_lock(7461)")
        await conn.execute(_SCHEMA.read_text())
