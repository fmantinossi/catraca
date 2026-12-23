# Carregado pelos outros scripts (". scripts/env.sh"), com a raiz do repositorio como
# diretorio corrente. Define COMPOSE_PROJECT_NAME e CATRACA_PORT; valores ja definidos valem.
#
# Clone principal: projeto "catraca", porta 8080. Worktree (.git e arquivo): nome e porta
# (8100 a 8899) derivam da branch, para que cada uma tenha containers, banco e porta proprios.

# Em hooks o Git exporta GIT_DIR e afins, que apontariam para outro repositorio.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE

if [ -f .git ]; then
  # Sem branch (HEAD solto), usa o nome da pasta.
  branch=$(git symbolic-ref --quiet --short HEAD) || branch=$(basename "$PWD")
  slug=$(printf '%s' "$branch" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9' '-')
  hash=$(printf '%s' "$branch" | cksum | cut -d ' ' -f 1)
  : "${COMPOSE_PROJECT_NAME:=catraca-$slug}"
  : "${CATRACA_PORT:=$((8100 + hash % 800))}"
else
  : "${COMPOSE_PROJECT_NAME:=catraca}"
  : "${CATRACA_PORT:=8080}"
fi
export COMPOSE_PROJECT_NAME CATRACA_PORT

compose() {
  docker compose --project-directory . -f compose.yaml "$@"
}
