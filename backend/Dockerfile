# Image shared by backend, worker, worker-ai and beat (only the command differs).
FROM python:3.14-slim

# libmagic: content-based attachment type detection (Constitution, Principle V).
RUN apt-get update \
    && apt-get install -y --no-install-recommends libmagic1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    PATH="/opt/venv/bin:$PATH" \
    # No telemetry, and no OPENAI_API_KEY: the AI is reached only through LiteLLM (research R4).
    AGNO_TELEMETRY=false

WORKDIR /app

# Dependencies first, for layer caching. The dev group (pytest etc.) is kept so that
# `docker compose run --rm backend pytest` works.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY . .

RUN useradd --create-home --uid 10001 app && chown -R app /app
USER app

EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
