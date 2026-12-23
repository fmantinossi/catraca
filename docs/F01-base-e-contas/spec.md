# Spec: F01 Base e contas

## 1. Technical Overview
Cria o esqueleto da aplicação (Clean Architecture em Python 3.12), o ambiente Docker, os gates, a seed e o acesso por sessão. Tudo que as outras features usam sem declarar nasce aqui.

**Included:** scripts, Compose, migrations, gates, layout HTML, cadastro, login, logout, papéis, guarda da área de organizador, `AGENTS.md`, `CLAUDE.md`, README inicial.
**Excluded:** eventos, compra, API de parceiros. A área de organizador existe como página vazia.

## 2. Architecture Impact
- `src/domain`, `src/usecase`, `src/infra`, `src/config` conforme a skill `clean-arch` e `linters/README.md` (nomes em snake_case, testes `*_test.py` ao lado do código).
- `src/main.py`: raiz de composição da web. `src/worker.py`: raiz de composição do worker (criado em F03; F01 não sobe worker).
- `migrations/`: Alembic. `templates/`: Jinja2. `tests/e2e/`: Playwright e fluxos HTTP, fora dos gates rápidos.

## 3. Technical Decisions
- **Web:** FastAPI + Uvicorn, HTML por Jinja2 com autoescape, formulários POST com redirect 303. Handlers independentes de framework (`HttpRequest`/`HttpResponse` próprios), como pede a skill. Handlers síncronos, executados no threadpool.
- **Banco:** Postgres 16, SQLAlchemy 2 síncrono com psycopg 3. Transação por `UnitOfWork` com `contextvars`; repositórios usam a conexão corrente. Isolamento READ COMMITTED com locks explícitos de linha.
- **Ordem de locks (vale para todas as features):** evento primeiro (`SELECT ... FOR UPDATE`), ingresso depois.
- **Dinheiro:** centavos inteiros. **Datas:** `timestamptz`; interface em America/Sao_Paulo.
- **IDs:** UUID v4 em texto.
- **Senha:** `hashlib.scrypt` com sal por usuário.
- **Sessão:** token aleatório em cookie `catraca_session` (HttpOnly, SameSite=Lax, Path=/); no banco só o SHA-256 do token; validade de 7 dias. SameSite=Lax cobre CSRF nos POSTs.
- **Papéis:** `participant` e `organizer`. O cadastro só cria `participant`, ignorando qualquer papel enviado.
- **Erros:** hierarquia da skill e `infra/http/error_handler.py`; HTML para a web. Rota inexistente ou recurso alheio: 404 genérico.
- **Ambiente:** `scripts/start.sh` constrói, sobe, migra, executa a seed e só termina quando `/health` responde. Porta padrão 8080 no clone principal. Em worktree (onde `.git` é arquivo), nome do projeto Compose e porta (8100 a 8899) derivam do nome da branch. `CATRACA_PORT` e `COMPOSE_PROJECT_NAME` sobrepõem. O Postgres não publica porta.
- **Sem `.env`:** todos os valores padrão são de desenvolvimento e ficam no Compose.
- **Derrubar:** `scripts/stop.sh` remove containers e rede e mantém os dados; `--clean` apaga também o volume.
- **Gates:** `scripts/run-gates.sh` roda os 7 gates da skill em container, com Postgres descartável em projeto Compose próprio (`compose.gates.yaml`), e remove tudo ao terminar, inclusive em falha. Um teste com banco usa o Postgres real; se o banco faltar, o teste falha, não é pulado.

## 4. Component Overview
- `domain/user`: `User`, `Email`, `HashedPassword`, `Role`, `UserId`; `domain/session`: `Session`.
- `usecase/user`: `register_user`, `authenticate_user`, `get_session_user`, `end_session`, `seed_users`.
- `infra/http/middleware`: sessão e exigência de papel. `infra/http/user`: handlers e rotas.
- `src/seed.py`: raiz de composição da seed.

## 5. API Contracts
- `GET /health` → 200 `{"status":"ok"}` com o banco acessível; 503 caso contrário.
- `GET /` → vitrine (vazia em F01).
- `GET|POST /cadastro` (`name`, `email`, `password`) → 303 para `/`; inválido 422; e-mail repetido 409.
- `GET|POST /entrar` (`email`, `password`) → participante 303 para `/`, organizador 303 para `/organizador`; inválido 401.
- `POST /sair` → 303 para `/`.
- `GET /organizador` → visitante 303 para `/entrar`; participante 403; organizador 200.

## 6. Data Model
- `users(id, name, email único em minúsculas, password_hash, role, created_at)`
- `sessions(token_hash PK, user_id FK, expires_at)`

**Seed:** `organizador.a@catraca.test`, `organizador.b@catraca.test`, `participante@catraca.test`, todos com senha `catraca123`. Upsert por e-mail.

## 7. Testing Strategy
Unidade para domínio e casos de uso com fakes em memória; integração com Postgres real para repositórios, sessão, rotas e seed executada duas vezes.
