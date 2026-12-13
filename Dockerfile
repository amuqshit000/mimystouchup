# syntax=docker/dockerfile:1
# Production image for the website (Gunicorn) and the background worker.
#   docker compose -f compose.prod.yml --env-file .env.production up -d --build

ARG PYTHON_IMAGE=python:3.14-slim
ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.13.10

FROM ${UV_IMAGE} AS uv

# --- build stage: compiled CSS, compiled translations and collected static files -----------
FROM ${PYTHON_IMAGE} AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project
COPY . .
# Throwaway values so settings import during the build; nothing connects to them.
ENV DJANGO_SETTINGS_MODULE=config.settings.prod \
    DJANGO_SECRET_KEY=build-only-value-not-used-at-runtime \
    DATABASE_URL=postgres://build:build@localhost:5432/build \
    SITE_URL=https://build.invalid
RUN .venv/bin/python manage.py tailwind build \
 && .venv/bin/python manage.py i18n_sync --compile-only \
 && .venv/bin/python manage.py collectstatic --noinput

# --- runtime stage -----------------------------------------------------------------------------
FROM ${PYTHON_IMAGE} AS runtime
COPY --from=uv /uv /usr/local/bin/uv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never \
    PATH="/app/.venv/bin:${PATH}" DJANGO_SETTINGS_MODULE=config.settings.prod
WORKDIR /app
RUN useradd --system --uid 10001 --create-home app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY --chown=app:app . .
COPY --from=build --chown=app:app /app/staticfiles ./staticfiles
COPY --from=build --chown=app:app /app/static/css/site.css ./static/css/site.css
COPY --from=build --chown=app:app /app/locale ./locale
RUN mkdir -p var/media var/private && chown -R app:app var \
 && chmod +x deploy/entrypoint.sh
USER app
EXPOSE 8000
ENTRYPOINT ["deploy/entrypoint.sh"]
CMD ["web"]
