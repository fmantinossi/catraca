#!/usr/bin/env sh
# Remove containers e rede e mantem os dados. Com --clean, apaga tambem o banco.
set -eu
cd "$(dirname -- "$0")/.."
. scripts/env.sh

case "${1:-}" in
  "") compose down --remove-orphans ;;
  --clean) compose down --remove-orphans --volumes ;;
  *) echo "Uso: $0 [--clean]" >&2; exit 2 ;;
esac
echo "Projeto $COMPOSE_PROJECT_NAME encerrado"
