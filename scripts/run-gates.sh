#!/usr/bin/env sh
# Roda os gates em container: a maquina so precisa de Docker e Git.
# Uso: ./scripts/run-gates.sh [fast|all]   (padrao: all; fast roda so tipos e lint)
#
# Cada execucao tem projeto Compose e Postgres proprios, removidos ao final, inclusive em
# falha. A imagem com as ferramentas fica como cache, identificada pelas dependencias.
set -eu

MODE="${1:-all}"
case "$MODE" in
  fast | all) ;;
  *) echo "Uso: $0 [fast|all]" >&2; exit 2 ;;
esac
cd "$(dirname -- "$0")/.."

gate() {
  echo "-> $1"
  shift
  "$@"
}

if [ "${IN_GATES_CONTAINER:-0}" = "1" ]; then
  gate "1. mypy (tipos)" mypy
  gate "2. ruff (lint)" ruff check .
  [ "$MODE" = "fast" ] && exit 0

  # Sem __init__.py o import-linter ignora a pasta em silencio.
  missing=$(find src/domain src/usecase src/infra src/config -name '*.py' -exec dirname {} \; |
    sort -u | while read -r dir; do [ -f "$dir/__init__.py" ] || echo "$dir"; done)
  if [ -n "$missing" ]; then
    echo "Falta __init__.py em:" "$missing" >&2
    exit 1
  fi
  cp -R src /tmp/src
  find /tmp/src -name '*_test.py' -exec rm {} +
  gate "3. import-linter (camadas)" env PYTHONPATH=/tmp/src lint-imports --no-cache
  gate "4. check_architecture (estrutura e ciclos)" python scripts/check_architecture.py
  gate "5. vulture (codigo morto)" vulture
  gate "6. deptry (dependencias)" deptry src
  gate "7. pytest (testes)" pytest
  echo "todos os gates passaram"
  exit 0
fi

# Em hooks o Git exporta GIT_DIR e afins; os comandos abaixo nao dependem deles.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE

GATES_IMAGE="catraca-gates:$(cat Dockerfile pyproject.toml uv.lock | git hash-object --stdin)"
export GATES_IMAGE
PROJECT="catraca-gates-$(date +%s)-$$"

compose() {
  docker compose -p "$PROJECT" --project-directory . -f compose.gates.yaml "$@"
}

cleanup() {
  status=$?
  trap - EXIT
  compose down --volumes --remove-orphans --timeout 1 >/dev/null 2>&1 ||
    echo "Aviso: nao foi possivel remover o projeto $PROJECT" >&2
  exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

docker image inspect "$GATES_IMAGE" >/dev/null 2>&1 ||
  docker build --target gates --tag "$GATES_IMAGE" .

deps=""
[ "$MODE" = "fast" ] && deps="--no-deps"
# shellcheck disable=SC2086
compose run --rm -T --user "$(id -u):$(id -g)" $deps gates \
  sh scripts/run-gates.sh "$MODE" </dev/null
