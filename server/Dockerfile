# Imagen del servidor de Ronda para Railway: Python 3.12 + dependencias con uv (uv.lock).
# Se usa Dockerfile en vez de la detección automática para que el arranque sea predecible.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
# La app web: copia de panel/ hecha con scripts/sync-web.sh.
COPY web ./web

# Railway pone PORT; una sola réplica (el despachador y el barrido viven en el proceso).
CMD ["sh", "-c", "/app/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
