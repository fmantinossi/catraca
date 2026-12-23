#!/usr/bin/env sh
# Dirige o produto no ar (./scripts/start.sh) com Playwright em container.
#
#   ./tests/e2e/run.sh                       roda todos os *.spec.mjs
#   ./tests/e2e/run.sh contas.spec.mjs       argumentos vao para "playwright test"
#   ./tests/e2e/run.sh - < roteiro.mjs       executa um roteiro avulso (modulo ES)
#
# BASE_URL chega ao navegador: por padrao, o servico web pela rede do Compose, que funciona
# igual em macOS e Linux. O host tambem responde em host.docker.internal.
# E2E_OUTPUT=<pasta do host> aparece no container como /output, para capturas de tela.
set -eu
cd "$(dirname -- "$0")/../.."
. scripts/env.sh

if [ -z "$(compose ps --quiet --status running web)" ]; then
  echo "O produto (projeto $COMPOSE_PROJECT_NAME) nao esta no ar. Rode ./scripts/start.sh" >&2
  exit 1
fi

IMAGE="catraca-e2e:$(cat tests/e2e/Dockerfile tests/e2e/package-lock.json | git hash-object --stdin)"
docker image inspect "$IMAGE" >/dev/null 2>&1 || docker build --tag "$IMAGE" tests/e2e

run() {
  docker run --rm --interactive --init --ipc=host \
    --network "${COMPOSE_PROJECT_NAME}_default" \
    --add-host host.docker.internal:host-gateway \
    --user "$(id -u):$(id -g)" \
    --env HOME=/tmp \
    --env NPM_CONFIG_UPDATE_NOTIFIER=false \
    --env BASE_URL="${BASE_URL:-http://catraca:8000}" \
    --volume "$PWD/tests/e2e:/e2e/specs:ro" \
    ${E2E_OUTPUT:+--volume "$E2E_OUTPUT:/output"} \
    "$IMAGE" "$@"
}

if [ "${1:-}" = "-" ]; then
  run node --input-type=module -
else
  run npx playwright test --config specs/playwright.config.mjs "$@" </dev/null
fi
