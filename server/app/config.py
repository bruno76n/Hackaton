"""Configuración de Ronda: todas las variables de entorno, sus valores por omisión y límites.

Es el único lugar donde se leen variables de entorno. Se leen de `os.environ` y,
solo si existe, de `server/.env` (para trabajar en local). Los topes y su porqué
están en docs/50-seguridad-y-limites.md.
"""

from datetime import time
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core import phones

_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
LOCAL_TEST_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/ronda_test"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE if _ENV_FILE.exists() else None,
        extra="ignore",
        case_sensitive=False,
    )

    product_name: str = "Ronda"

    # Base de datos: en Railway es Neon; en local o en pruebas, el Postgres de la sesión.
    database_url: str = ""
    test_database_url: str = LOCAL_TEST_DATABASE_URL

    public_base_url: str = ""

    # Lector
    ronda_anthropic_api_key: str = ""
    reader_model: str = "claude-sonnet-5-5"

    # Voz
    retell_api_key: str = ""
    retell_llm_id: str = ""
    retell_agent_id: str = ""
    retell_voice_id: str = ""
    retell_from_number: str = ""
    functions_secret: str = ""

    # Telnyx (solo para importar el número con setup_retell.py)
    telnyx_sip_username: str = ""
    telnyx_sip_password: str = ""
    telnyx_termination_uri: str = ""

    # Acceso y seguridad
    access_codes: str = ""
    demo_safe_mode: bool = True
    test_phone_numbers: str = ""
    allowed_demo_numbers: str = ""
    calling_hours: str = "08:00-21:00"
    business_tz: str = "America/Mexico_City"

    # Topes
    max_people_per_task: int = 20
    max_tasks_per_code_per_day: int = 10
    max_calls_per_day: int = 150
    max_concurrent_calls: int = 5
    max_concurrent_calls_global: int = 10
    max_slots_per_task: int = 40
    max_upload_mb: int = 10
    hold_seconds: int = 120

    # Railway pone el commit desplegado; sirve de versión en /health.
    railway_git_commit_sha: str = ""

    @field_validator("calling_hours")
    @classmethod
    def _check_calling_hours(cls, value: str) -> str:
        parse_calling_hours(value)
        return value

    @property
    def effective_database_url(self) -> str:
        """La base que usa el servidor: DATABASE_URL o, si no hay, la local de pruebas."""
        return self.database_url or self.test_database_url

    @property
    def version(self) -> str:
        return self.railway_git_commit_sha[:7] or "dev"

    @property
    def calling_window(self) -> tuple[time, time]:
        return parse_calling_hours(self.calling_hours)

    @property
    def safe_numbers(self) -> set[str]:
        """Números permitidos en modo seguro, normalizados a E.164."""
        raw = _split_csv(self.test_phone_numbers) | _split_csv(self.allowed_demo_numbers)
        return {e164 for e164 in map(phones.normalize, raw) if e164}

    def parsed_access_codes(self) -> list[tuple[str, str]]:
        """`ACCESS_CODES="bruno:CODIGO1,jueces:CODIGO2"` → [(etiqueta, código)]."""
        pairs = []
        for item in _split_csv(self.access_codes):
            label, sep, code = item.partition(":")
            if sep and label.strip() and code.strip():
                pairs.append((label.strip(), code.strip()))
        return pairs


def parse_calling_hours(value: str) -> tuple[time, time]:
    """`"08:00-21:00"` → (08:00, 21:00). Falla si el formato no es ese."""
    start, sep, end = value.partition("-")
    if not sep:
        raise ValueError("CALLING_HOURS debe verse como 08:00-21:00")
    return time.fromisoformat(start.strip()), time.fromisoformat(end.strip())


def _split_csv(value: str) -> set[str]:
    return {part.strip() for part in value.split(",") if part.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
