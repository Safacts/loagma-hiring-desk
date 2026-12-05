FROM oven/bun:1.4.5 AS frontend-build

WORKDIR /app/frontend
COPY frontend/package.json frontend/bun.lock ./
RUN bun install --frozen-lockfile
COPY frontend/ ./
RUN bun run build

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings \
    PYTHONPATH=/app/backend \
    PATH="/app/.venv/bin:${PATH}"

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.12.0 /uv /uvx /bin/
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY backend/ backend/
COPY --from=frontend-build /app/frontend/dist/ frontend/dist/
COPY docker/entrypoint.sh /entrypoint.sh

RUN sed -i 's/\r$//' /entrypoint.sh \
    && useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data /app/media /app/staticfiles \
    && chown -R appuser:appuser /app /entrypoint.sh \
    && chmod +x /entrypoint.sh

ENV DATABASE_URL= \
    MEDIA_ROOT=/app/media \
    STATIC_ROOT=/app/staticfiles \
    SQLITE_PATH=/app/data/db.sqlite3 \
    DJANGO_DEBUG=0 \
    DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

USER appuser
EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
