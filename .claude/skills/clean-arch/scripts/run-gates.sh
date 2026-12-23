#!/usr/bin/env sh
# Roda os gates dentro de um container: a maquina so precisa de Docker.
# Uso: sh scripts/run-gates.sh [fast|all]   (padrao: all)
# GATES_LOCAL=1 usa o uv instalado na maquina em vez do container.
set -eu

MODE="${1:-all}"
IMAGE="${GATES_IMAGE:-ghcr.io/astral-sh/uv:python3.12-bookworm-slim}"
cd "$(dirname -- "$0")/.."

if [ "${GATES_LOCAL:-0}" != "1" ] && [ "${IN_GATES_CONTAINER:-0}" != "1" ]; then
  exec docker run --rm \
    --user "$(id -u):$(id -g)" \
    -e HOME=/tmp -e IN_GATES_CONTAINER=1 \
    -e UV_CACHE_DIR=/tmp/uv-cache -e UV_PROJECT_ENVIRONMENT=/tmp/venv \
    -v "$PWD":/app -w /app \
    "$IMAGE" sh scripts/run-gates.sh "$MODE"
fi

export PYTHONPATH=src
export PYTHONDONTWRITEBYTECODE=1

gate() {
  echo "-> $1"
  shift
  uv run "$@"
}

gate "1. mypy (tipos)" mypy
gate "2. ruff (lint)" ruff check .
[ "$MODE" = "fast" ] && exit 0
gate "3. import-linter (camadas)" lint-imports
gate "4. check_architecture (estrutura e ciclos)" python scripts/check_architecture.py
gate "5. vulture (codigo morto)" vulture
gate "6. deptry (dependencias)" deptry src
gate "7. pytest (testes)" pytest
echo "todos os gates passaram"
