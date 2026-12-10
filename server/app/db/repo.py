"""Consultas a Postgres. Sabe de SQL y nada de HTTP.

Las consultas que cambian estados o horarios son una sola sentencia
`UPDATE ... WHERE <condición> RETURNING` (nunca «leer y luego escribir»), para que
dos llamadas al mismo tiempo no se pisen. Ver docs/11-datos.md y docs/22-horarios.md.
"""

from app.db.pool import get_pool

# ---------- Códigos de acceso ----------


async def sync_access_codes(pairs: list[tuple[str, str]]) -> None:
    """Carga los códigos de ACCESS_CODES. Los que ya no están quedan inactivos."""
    async with get_pool().connection() as conn, conn.transaction():
        await conn.execute("UPDATE access_codes SET active = false")
        for label, code in pairs:
            await conn.execute(
                """INSERT INTO access_codes (code, label, active) VALUES (%s, %s, true)
                   ON CONFLICT (code) DO UPDATE SET label = EXCLUDED.label, active = true""",
                (code, label),
            )


async def get_active_code_label(code: str) -> str | None:
    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT label FROM access_codes WHERE code = %s AND active", (code,)
        )
        row = await cur.fetchone()
    return row["label"] if row else None
