# syntax=docker/dockerfile:1
# Python golden path: dependencies installed with uv from the committed uv.lock, run as UID 10001
# with a read-only root filesystem. Base images are pinned by digest; Renovate/Dependabot bump them.

FROM docker.io/library/python:3.12.16-slim-trixie@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 AS base

# Runtime dependencies only, into /app/.venv, compiled to bytecode (the root filesystem is
# read-only at runtime, so nothing can be compiled later).
FROM base AS deps
COPY --from=ghcr.io/astral-sh/uv:0.13.14@sha256:c27ad011934a5ce853963fef628d402706dac38f6621bf9ccdae416e8fb225e8 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1
WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev
COPY app ./app
COPY migrations ./migrations
RUN python -m compileall -q app migrations

FROM base
# pip and its vendored packages are not needed at runtime.
RUN rm -rf /usr/local/lib/python3.12/site-packages/pip* /usr/local/bin/pip*
WORKDIR /app
ENV PATH=/app/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
COPY --from=deps /app/.venv ./.venv
COPY --from=deps /app/app ./app
COPY --from=deps /app/migrations ./migrations
COPY alembic.ini ./
USER 10001:10001
EXPOSE 8080
# Migrations (chart init container): python -m alembic upgrade head
CMD ["python", "-m", "app"]
