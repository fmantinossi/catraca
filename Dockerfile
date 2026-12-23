FROM ghcr.io/astral-sh/uv:0.14.0-python3.12-trixie-slim AS base
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_NO_CACHE=1 \
    UV_PYTHON_DOWNLOADS=0 \
    PATH=/opt/venv/bin:$PATH \
    PYTHONPATH=/app/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml uv.lock ./

# Ferramentas dos gates. O código não entra na imagem: é montado em /app.
FROM base AS gates
RUN uv sync --locked

# Produto: web, migrations e seed usam a mesma imagem.
FROM base AS app
RUN uv sync --locked --no-dev
COPY alembic.ini ./
COPY migrations ./migrations
COPY templates ./templates
COPY src ./src
USER nobody
CMD ["uvicorn", "main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
