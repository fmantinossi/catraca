# Catraca: guia para agentes

Venda de ingressos para eventos pequenos. Python 3.12, FastAPI, Jinja2, SQLAlchemy 2 e Postgres 16, tudo em Docker. A máquina precisa só de Docker e Git.

## Comandos

| Comando | Efeito |
|---|---|
| `./scripts/start.sh` | Constrói, sobe, migra e executa a seed. Termina quando a web responde e o worker está saudável, e imprime o endereço. Pode ser repetido. |
| `./scripts/stop.sh` | Remove containers e rede e mantém os dados. Com `--clean`, apaga também o banco. |
| `./scripts/run-gates.sh` | Roda os sete gates em container, com Postgres próprio, e limpa tudo ao final. Com `fast`, só tipos e lint. |
| `./tests/e2e/run.sh` | Dirige a interface do produto no ar com Playwright em container. Não faz parte dos gates. |
| `git config core.hooksPath .githooks` | Ativa os hooks, uma vez por clone: `pre-commit` roda os gates rápidos e `pre-push`, todos. |

Contas da seed, com a senha `catraca123`: `organizador.a@catraca.test`, `organizador.b@catraca.test` e `participante@catraca.test`.

## Worktrees

Cada worktree roda o próprio produto, ao mesmo tempo que as outras. No clone principal, o projeto Compose é `catraca` e a porta é 8080. Em worktree, o nome do projeto e a porta (8100 a 8899) derivam da branch. Use os mesmos comandos, a partir da worktree, e leia o endereço que `start.sh` imprime.

`COMPOSE_PROJECT_NAME` e `CATRACA_PORT` substituem os valores derivados. Passe os mesmos valores para `start.sh`, `stop.sh` e `tests/e2e/run.sh`:

```sh
COMPOSE_PROJECT_NAME=catraca-aval CATRACA_PORT=8200 ./scripts/start.sh
```

Antes de remover uma worktree, rode nela `./scripts/stop.sh --clean`.

## Worker do gateway

O serviço `worker` (`src/worker.py`) aplica as respostas do gateway simulado. A compra grava na mesma transação o ingresso e a cobrança, com o resultado e o vencimento (`due_at`); a cada 200 ms o worker aplica as vencidas, uma transação por cobrança. Tudo fica no banco: parar e subir retoma as pendentes. O número do cartão nunca é gravado.

- Logs: `. scripts/env.sh && docker compose logs worker`.
- Final do cartão: `0001` aprova e `0002` recusa em 2 a 4 s; `0003` aprova e `0004` recusa em 31 a 38 s; qualquer outro recusa em 2 a 4 s.
- `GATEWAY_DELAY_SCALE=0.1 ./scripts/start.sh` encurta a demora das compras seguintes. Só para testes: a avaliação usa o padrão, 1.

## API de parceiros

Endereço, chave e exemplos estão no README. Todo caminho sob `/api/partner` passa por `PartnerApiMiddleware`, que confere `X-Api-Key` antes de ler o corpo, não usa sessão e responde só JSON. `PartnerErrorMiddleware`, em cada rota, traduz os erros de domínio nos códigos do contrato. A chave vem de `PARTNER_API_KEY`; se mudar o padrão, passe o mesmo valor para `tests/e2e/run.sh`.

## Navegador

Com o produto no ar:

```sh
./tests/e2e/run.sh                      # todos os fluxos
./tests/e2e/run.sh contas.spec.mjs      # um arquivo
```

Para um roteiro avulso, sem criar arquivo no projeto (`E2E_OUTPUT` é uma pasta sua, já existente, para as capturas):

```sh
E2E_OUTPUT=/caminho/da/pasta ./tests/e2e/run.sh - <<'EOF'
import { chromium } from '@playwright/test';
const browser = await chromium.launch();
const page = await browser.newPage({ baseURL: process.env.BASE_URL });
await page.goto('/entrar');
await page.getByLabel('E-mail').fill('organizador.a@catraca.test');
await page.getByLabel('Senha').fill('catraca123');
await page.getByRole('button', { name: 'Entrar' }).click();
await page.getByRole('heading', { name: 'Área do organizador' }).waitFor();
await page.screenshot({ path: '/output/organizador.png' });
await browser.close();
EOF
```

## Regras

- **Camadas:** `src/infra` depende de `src/usecase`, que depende de `src/domain`. Nunca o contrário. Siga `.claude/skills/clean-arch/SKILL.md` e, para os nomes em Python, `.claude/skills/clean-arch/linters/README.md`.
- **Locks:** evento primeiro (`SELECT ... FOR UPDATE`), ingresso depois. Vale para todo código que grave um ingresso ou a lotação. Quem parte do ingresso lê o `event_id` sem trava, trava o evento e relê o ingresso travado, como em `settle_charge_usecase.py`.
- **Vagas:** conte só depois de travar o evento, em outro comando (`TicketQueries.count_occupied`). O que ocupa vaga está em `OCCUPYING_STATUSES`; para exibir, use `EventView.available_seats` ou, em SQL, a expressão `available_seats` de `src/infra/persistence/ticket_tables.py`.
- **À venda:** publicado, não cancelado e com início depois do relógio. A definição é `Event.is_on_sale(now)`; em consultas, `EventQueries.list_on_sale` e `on_sale_detail`. Vale para vitrine, API e compra, não para gestão, check-in, cancelamento nem ingressos já vendidos.
- **Cartão:** nunca grave, registre em log nem devolva na página o número do cartão.
- **Transação:** operação com mais de uma escrita usa `UnitOfWork.run`. Repositórios e queries acessam o banco só por `current_connection`.
- **Dinheiro:** centavos inteiros. Nunca `float`.
- **Datas:** `timestamptz` no banco, com fuso no código; a interface mostra America/Sao_Paulo.
- **Acesso:** o papel é exigido na rota (`RoleMiddleware`); a posse do recurso, no caso de uso. Recurso alheio responde 404, como o inexistente.
- **Variáveis de ambiente:** só em `src/config/env.py`, com valor padrão de desenvolvimento em `compose.yaml` e em `compose.gates.yaml`. O produto sobe sem `.env`.
- **Testes:** ficam ao lado do código (`x_test.py`). Os que usam banco usam Postgres real. Teste pulado reprova o gate.
- **Gate que falha:** corrija o código, não o gate. `--no-verify` é proibido.
- **Quem implementa não avalia:** a avaliação de uma feature é feita por outro agente, contra o `contract.md`, exercitando o produto no ar.
- **Relatórios são imutáveis:** nunca edite nem apague um relatório de avaliação; uma nova avaliação gera um novo arquivo.
- **Textos da interface:** em português. HTML semântico, com `label` ligado a cada campo.

## Como acrescentar uma feature

Features são implementadas em paralelo. Crie arquivos próprios e altere o mínimo de linhas comuns.

1. **Código:** uma pasta com o nome da feature em cada camada, com `__init__.py` vazio.
2. **Composição e rotas:** um `src/compose_<feature>.py` que instancia os casos de uso e devolve `list[HttpRoute]`. Em `src/main.py` entram só o import e uma linha na lista de rotas.
3. **Tabelas:** um arquivo de tabelas em `src/infra/persistence` e uma migration em `migrations/versions`, com `revision` iniciada pelo ID da feature. Aponte `down_revision` para a última migration existente ao começar. Duas features podem partir da mesma: `start.sh` e os testes sobem todas as pontas.
4. **Formulários:** o handler do POST deixa o erro de domínio subir. `FormErrorMiddleware(página, handler)` reexibe a página do GET com os valores enviados e a mensagem. Use os macros de `templates/_form.html`.
5. **Página de gestão do evento:** é uma lista de seções. Veja "Seção na gestão do evento", abaixo.
6. **Resposta que não é página (API):** envolva o handler em um middleware próprio que traduza os erros em JSON, como `FormErrorMiddleware` faz para formulários.
7. **Testes:** as fixtures `client`, `database` e `config` de `conftest.py` já entregam o banco migrado e vazio, com qualquer tabela nova. `publish_event(lotação)` grava um evento à venda. Fluxos de navegador vão em um arquivo próprio em `tests/e2e`.

### Ingressos: o que já existe

O esquema já tem tudo o que API, check-in, cancelamento e painel gravam ou leem (os cinco status, `checked_in_at`, comprador sem conta): essas features não criam migrations.

- **Comprar em outro canal:** `compose_purchase(shared)`, de `src/compose_ticket.py`, devolve o `PurchaseTicketUseCase`. Sem conta, omita `buyer_user_id`. As recusas, na ordem, são `DomainError` (cartão ou e-mail inválido), `NotFoundError` (evento fora de venda, inclusive id mal formado) e `SoldOutError`.
- **Mudar um ingresso:** `Ticket.check_in`, `cancel` e `refund`, cada um com o próprio erro para o estado errado. `TicketCode.create` aceita minúsculas e espaços nas pontas; `TicketRepository.find_by_code_for_update(event_id, code)` devolve `None` para código de outro evento.
- **Vagas de um ou de vários eventos:** `EventView.available_seats`, em qualquer consulta de `EventQueries`; zero em evento cancelado.
- **Listar eventos à venda:** `ListStorefrontEventsUseCase`, paginado, com `available_seats` em cada evento.

### Seção na gestão do evento

`GET /organizador/eventos/{event_id}` mostra os dados do evento e, na ordem da composição, as seções registradas. Uma feature acrescenta a sua sem alterar a página nem as outras seções:

1. **Template:** `templates/organizer/manage/<secao>.html`, com uma `<section>`. Recebe `event` (`EventView`), `section.data`, `form` e `form_error`. A seção decide o que mostrar em cada `event.status`; em evento cancelado, nenhum formulário.
2. **Registro:** `compose_<feature>(shared, manage_page)` chama `manage_page.add_section(ManageSection("organizer/manage/<secao>.html", load))` e devolve as rotas. `load` é opcional: recebe o `EventView`, só depois de conferida a posse, e devolve o `section.data`.
3. **`src/main.py`:** a linha `*compose_<feature>(shared, manage_page),`. A posição dela na lista é a posição da seção; o painel, que não tem rota, é composto antes da lista e fica em primeiro. Se duas features conflitarem aqui, mantenha as duas linhas.
4. **Ação:** `POST /organizador/eventos/{event_id}/<acao>`, sempre com o parâmetro `event_id`, em `RoleMiddleware(Role.ORGANIZER, FormErrorMiddleware(manage_page, handler))`. O caso de uso recebe `actor_id`, lê o evento com `find_by_id_for_update` dentro de `UnitOfWork.run` e lança `EventNotFoundError` se ele não existir ou não for do ator, antes de qualquer outra validação.
5. **Resposta da ação:**
   - redirecionar para a gestão: `redirect(...)`;
   - recusar: deixe subir um `DomainError` ou `ConflictError`. Com `field`, a mensagem aparece no campo da seção; sem `field`, no topo da página;
   - reexibir com mensagem de sucesso: `manage_page.handle(replace(req, notice="..."))`;
   - mostrar a mensagem dentro da seção: `section_message`, como em `check_in_ticket_handler.py`.

Os nomes dos campos não podem se repetir entre seções. A edição já usa `name`, `starts_at`, `venue`, `capacity` e `price`; o check-in, `code`.

Os templates têm os filtros `brl` (centavos em `R$ 1.234,56`) e `date_time` (data em São Paulo).

## Mapa dos artefatos

| Caminho | Conteúdo |
|---|---|
| `docs/PRD.md` | Requisitos, regras R01 a R13, dependências entre features e critérios de aceite |
| `docs/prd_progress.json` | Estado de cada feature |
| `docs/F01-base-e-contas`, `docs/F02-eventos`, `docs/F03-compra-e-ingressos`, `docs/F04-api-de-parceiros`, `docs/F05-check-in`, `docs/F06-cancelamento`, `docs/F07-painel` | Uma pasta por feature: `spec.md`, `plan.md`, `contract.md` e os relatórios de avaliação |
| `.claude/skills` | Skills do processo: `prd-writer`, `spec-writer`, `implement-feature`, `evaluator`, `fix-runner` e as demais |
| `src/domain` | Entidades, objetos de valor, erros e interfaces |
| `src/usecase` | Casos de uso |
| `src/infra` | HTTP, repositórios, consultas de leitura (`queries`), gateways e transação |
| `src/config/env.py` | Leitura das variáveis de ambiente |
| `src/main.py` | Raiz de composição da web; a composição de cada feature fica em `src/compose_<feature>.py` |
| `src/seed.py` | Raiz de composição da seed |
| `src/worker.py` | Raiz de composição e laço do worker do gateway |
| `templates` | Páginas Jinja2: `user` (contas), `event` (vitrine e página do evento, com a compra), `ticket` ("Meus ingressos"), `organizer` (área do organizador) e `organizer/manage` (seções da gestão) |
| `migrations/versions` | Migrations do Alembic |
| `conftest.py` | Fixtures dos testes |
| `tests/e2e` | Fluxos de navegador com Playwright. `fluxo-completo.spec.mjs` percorre o produto inteiro; `support.mjs` tem os passos comuns |
| `scripts` | Subir, derrubar, gates e verificação de arquitetura |
| `.githooks` | Hooks do Git |
| `compose.yaml` | Ambiente do produto |
| `compose.gates.yaml` | Ambiente descartável dos gates |
