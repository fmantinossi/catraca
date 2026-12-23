#!/usr/bin/env sh
# Constroi, sobe, migra e executa a seed. So termina com ele respondendo.
# Repetir e seguro: atualiza o que mudou e mantem os dados.
set -eu
cd "$(dirname -- "$0")/.."
. scripts/env.sh

URL="http://localhost:$CATRACA_PORT"

compose build
compose up --detach --wait db
compose run --rm -T web alembic upgrade heads </dev/null
compose run --rm -T web python src/seed.py </dev/null
if ! compose up --detach --wait --remove-orphans; then
  compose ps --all >&2
  compose logs --tail 40 >&2
  echo "Falha ao subir. Se a porta $CATRACA_PORT estiver em uso, defina CATRACA_PORT." >&2
  exit 1
fi

# --wait ja garantiu /health dentro do container; aqui confere a porta publicada.
if command -v curl >/dev/null 2>&1; then
  case "$(curl --silent --max-time 10 --retry 5 --retry-connrefused "$URL/health")" in
    *'"ok"'*) ;;
    *) echo "O produto subiu, mas $URL/health nao responde: a porta e de outro processo?" >&2
       exit 1 ;;
  esac
fi

echo "Catraca no ar em $URL (projeto $COMPOSE_PROJECT_NAME)"
