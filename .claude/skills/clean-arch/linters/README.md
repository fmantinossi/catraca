# Linters e gates (Python)

Configuracao que verifica as regras da skill `clean-arch` em backends Python 3.12+.
Os gates rodam em container; a maquina so precisa de Git e Docker.

## Instalacao no projeto

A partir da raiz do backend (que e tambem a raiz do repositorio Git):

```bash
SKILL=.claude/skills/clean-arch
cp $SKILL/linters/pyproject.toml .
mkdir -p scripts .githooks src/domain src/usecase src/infra src/config
touch src/domain/__init__.py src/usecase/__init__.py src/infra/__init__.py src/config/__init__.py
cp $SKILL/scripts/check_architecture.py $SKILL/scripts/run-gates.sh scripts/
cp $SKILL/linters/githooks/* .githooks/
git config core.hooksPath .githooks
```

Se o backend ficar em uma subpasta (ex.: `apps/backend`), ajuste o caminho do script nos hooks.

## Gates

`sh scripts/run-gates.sh` roda todos; `sh scripts/run-gates.sh fast` roda os dois primeiros.

| # | Ferramenta | Substitui | O que verifica |
|---|------------|-----------|----------------|
| 1 | mypy --strict | tsc | tipos |
| 2 | ruff | ESLint | lint, `Any` explicito, imports relativos |
| 3 | import-linter | dependency-cruiser | camadas e bibliotecas de I/O no nucleo |
| 4 | check_architecture.py | check-architecture.ts, regras de AST, madge | estrutura, setters, env, handlers, ciclos |
| 5 | vulture | knip | codigo morto (mais limitado que o knip) |
| 6 | deptry | knip | dependencias nao usadas ou nao declaradas |
| 7 | pytest | vitest | testes (falha se nao houver nenhum) |

Hooks: `pre-commit` roda 1-2 e `pre-push` roda tudo. `--no-verify` e proibido.

## Convencoes de nomes

Arquivos em `snake_case`, pois pontos e hifens impedem o import em Python:

| TypeScript | Python |
|------------|--------|
| `user.entity.ts` | `user_entity.py` |
| `email.vo.ts` | `email_vo.py` |
| `create-user.usecase.ts` / `.dto.ts` | `create_user_usecase.py` / `create_user_dto.py` |
| `user.repository.ts` (interface) | `user_repository.py` |
| `user.prisma-repository.ts` | `user_sqlalchemy_repository.py` |
| `user.in-memory-repository.ts` | `user_in_memory_repository.py` |
| `create-user.handler.ts` | `create_user_handler.py` |
| `x.spec.ts` | `x_test.py` |

- Importe a partir de `src/`: `from domain.user.user_entity import User`.
- `__init__.py` fica vazio (excecao: `infra/http/__init__.py`).
- Python nao tem construtor privado: entidades e VOs so sao instanciados no proprio modulo,
  e o resto do codigo usa `create()` / `restore()`.
- `os.environ` e `os.getenv` so em `src/config/env.py`.
