# Implementation Plan: F01 Base e contas

### Stage 1: Esqueleto e gates
1. Instalar arquivos da skill (`pyproject.toml`, `check_architecture.py`, hooks), fixar dependências com `uv.lock`.
2. Criar `config/env.py`, erros, IDs, `UnitOfWork`, tipos HTTP, adaptador FastAPI e `/health`.
3. Criar `compose.gates.yaml` e `scripts/run-gates.sh`, com Postgres descartável e limpeza garantida.

### Stage 2: Ambiente
1. `Dockerfile`, `compose.yaml`, Alembic e migration inicial.
2. `scripts/env.sh`, `start.sh`, `stop.sh`, com isolamento por worktree.

### Stage 3: Contas e sessão
1. Domínio, casos de uso, repositórios e fakes de usuário e sessão.
2. Seed idempotente ligada à subida.

### Stage 4: Interface e acesso
1. Layout, cadastro, login, logout, vitrine vazia e área de organizador vazia.
2. Middleware de sessão e guarda por papel.

### Stage 5: Documentação e ferramentas de verificação
1. `AGENTS.md`, `CLAUDE.md`, README com comandos, endereços e credenciais.
2. Container Playwright em `tests/e2e/` para dirigir a interface.
