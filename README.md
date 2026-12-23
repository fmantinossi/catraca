# Catraca

Venda de ingressos para eventos pequenos: vitrine para participantes, gestão para organizadores e API para parceiros.

## Como rodar

É preciso ter Docker em execução e Git. Não há configuração a fazer: nenhum `.env` é necessário.

```sh
./scripts/start.sh          # constrói, sobe, migra e cria as contas; termina com o produto respondendo
./scripts/stop.sh           # derruba e mantém os dados
./scripts/stop.sh --clean   # derruba e apaga também o banco
./scripts/run-gates.sh      # tipos, lint, arquitetura, código morto, dependências e testes
./tests/e2e/run.sh          # fluxos no navegador; exige o produto no ar e leva pouco mais de um minuto
```

`start.sh` pode ser repetido. Os gates usam containers e banco próprios, removidos ao final, e não precisam do produto no ar.

Se a porta 8080 estiver ocupada, escolha outra: `CATRACA_PORT=8200 ./scripts/start.sh`. Em uma worktree do Git, a porta é outra, derivada da branch: use o endereço que `start.sh` imprime.

## Endereços

| | Endereço |
|---|---|
| `$WEB`: vitrine, contas e gestão | <http://localhost:8080> |
| `$API`: API de parceiros | `http://localhost:8080` (rotas sob `/api/partner`) |

O mesmo processo atende os dois. No navegador: `/` é a vitrine, `/cadastro` cria conta de participante, `/entrar` inicia a sessão, `/meus-ingressos` lista as compras e `/organizador` é a área do organizador. Cada evento é gerido em `/organizador/eventos/{id}`: painel, check-in, publicação, edição e cancelamento.

## Credenciais

| Conta | E-mail | Senha |
|---|---|---|
| Organizador A | `organizador.a@catraca.test` | `catraca123` |
| Organizador B | `organizador.b@catraca.test` | `catraca123` |
| Participante | `participante@catraca.test` | `catraca123` |

Chave de parceiro (`$KEY`), no cabeçalho `X-Api-Key`: `catraca-parceiro-dev`. Para usar outra: `PARTNER_API_KEY=outra-chave ./scripts/start.sh`.

São valores de desenvolvimento. O produto só atende na máquina local.

O final do cartão, de 16 dígitos, decide a resposta do gateway simulado:

| Final | Resposta | Demora |
|---|---|---|
| `0001` | aprova | 2 a 5 s |
| `0002` | recusa | 2 a 5 s |
| `0003` | aprova | 30 a 40 s |
| `0004` | recusa | 30 a 40 s |
| outro | recusa | 2 a 5 s |

## API de parceiros

```sh
API=http://localhost:8080
KEY=catraca-parceiro-dev

# Eventos à venda. Copie o "id" de um deles.
curl -s -H "X-Api-Key: $KEY" "$API/api/partner/events"

# Compra de um ingresso: 202 com ticketId, code e status "pending".
EVENTO=id-do-evento
curl -s -X POST "$API/api/partner/events/$EVENTO/purchases" \
  -H "X-Api-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"buyerEmail":"ana@example.com","cardNumber":"4000000000000001"}'

# Consulta de um ingresso, de qualquer canal de venda.
INGRESSO=ticketId-da-compra
curl -s -H "X-Api-Key: $KEY" "$API/api/partner/tickets/$INGRESSO"
```

As respostas são sempre JSON. Os erros têm o formato `{"error":"<código>"}`:

| Status | Código | Quando |
|---|---|---|
| 401 | `unauthorized` | Chave ausente ou inválida |
| 422 | `invalid_request` | Campo faltando, e-mail mal formado ou cartão sem 16 dígitos |
| 404 | `event_not_available` | Evento inexistente ou fora de venda |
| 409 | `sold_out` | Sem vaga |
| 404 | `ticket_not_found` | Ingresso inexistente |

Fora do contrato, rota inexistente responde 404 com `not_found`, e falha inesperada, 500 com `internal_error`.

## Mapa dos artefatos

| Caminho | Conteúdo |
|---|---|
| [docs/PRD.md](docs/PRD.md) | Requisitos, regras R01 a R13, contrato da API, dependências e critérios de aceite |
| [docs/prd_progress.json](docs/prd_progress.json) | Estado de cada feature |
| [AGENTS.md](AGENTS.md) | Guia de desenvolvimento: comandos, regras do código e mapa do repositório |
| [.claude/skills](.claude/skills) | Skills usadas no processo, da escrita do PRD à avaliação |

Cada feature tem uma pasta com `spec.md` (desenho técnico), `plan.md` (etapas) e `contract.md` (comportamento verificável). Os relatórios de avaliação, `eval-report-<data>.md`, ficam na mesma pasta.

| Feature | Pasta | Wave |
|---|---|---|
| F01 Base e contas | [docs/F01-base-e-contas](docs/F01-base-e-contas) | 1 |
| F02 Eventos | [docs/F02-eventos](docs/F02-eventos) | 2 |
| F03 Compra e ingressos | [docs/F03-compra-e-ingressos](docs/F03-compra-e-ingressos) | 3 |
| F04 API de parceiros | [docs/F04-api-de-parceiros](docs/F04-api-de-parceiros) | 4 |
| F05 Check-in | [docs/F05-check-in](docs/F05-check-in) | 4 |
| F06 Cancelamento | [docs/F06-cancelamento](docs/F06-cancelamento) | 4 |
| F07 Painel | [docs/F07-painel](docs/F07-painel) | 5 |

A wave 4 foi feita em paralelo, com uma branch e um PR por feature:

- F05: <https://github.com/fmantinossi/catraca/pull/5>
- F04: <https://github.com/fmantinossi/catraca/pull/6>
- F06: <https://github.com/fmantinossi/catraca/pull/7>

F05 e F06 foram avaliadas de novo depois de integrar as da mesma wave que ficaram prontas antes. Por isso têm mais de um relatório. A F05 passou por mais uma avaliação depois que a F07 mudou a tela do check-in.

## Decisões

### Stack

Python 3.12, FastAPI, Jinja2, SQLAlchemy 2 e Postgres 16, em Docker Compose.

- **Postgres:** a lotação depende de travar uma linha dentro de uma transação, e o banco faz isso com `SELECT ... FOR UPDATE`. Os testes de concorrência usam Postgres real.
- **HTML gerado no servidor:** o estado novo aparece ao recarregar, e tempo real está fora do escopo. Há um único serviço web, sem etapa de build de interface. As ações funcionam sem JavaScript; ele só evita envio e leitura repetidos no check-in.
- **Camadas:** `infra` depende de `usecase`, que depende de `domain`. Os gates reprovam a direção contrária.
- **Docker para tudo:** produto, gates e testes de navegador rodam em containers. Cada worktree tem containers, banco e porta próprios, o que permitiu a wave paralela.

### Lotação sob concorrência (R07)

Os dois canais usam o mesmo caso de uso, [purchase_ticket_usecase.py](src/usecase/ticket/purchase_ticket_usecase.py). Em uma transação, ele trava a linha do evento, conta pendentes e confirmados e só então grava o ingresso. A contagem é um comando separado, posterior ao lock: assim ela enxerga o que a compra anterior gravou. Edição de lotação, resposta do gateway e cancelamento travam a mesma linha.

As provas:

- **Teste com threads:** `test_simultaneous_purchases_never_exceed_the_capacity` faz 30 compras simultâneas em lotação 5, em 10 eventos, e exige sempre 5 aceitas, 25 recusadas e 5 vagas ocupadas. Há testes iguais por HTTP na vitrine e na API, e outros que misturam compra com redução de lotação, com resposta do gateway e com cancelamento.
- **O teste falha sem o lock:** em uma cópia do projeto sem o `FOR UPDATE` da leitura do evento, 9 testes falharam, entre eles esse. Na primeira rodada, 10 compras foram aceitas em lotação 5.
- **Produto no ar:** `tests/e2e/parceiros.spec.mjs` faz 10 rodadas de 30 compras pela API, com 5 respostas 202 e 25 respostas 409 em cada. O [relatório da F03](docs/F03-compra-e-ingressos/eval-report-2026-12-23T15-33-23Z.md) registra mais 30 rodadas de 60 compras pela vitrine, sem nenhuma venda acima da lotação.

### Resposta assíncrona do gateway

A compra grava o ingresso pendente e a cobrança na mesma transação e responde sem esperar. A cobrança guarda o resultado simulado e o horário em que ele vence. Um processo separado, [worker.py](src/worker.py), aplica as respostas vencidas a cada 200 ms.

Como tudo está no banco, reiniciar o produto não perde resposta. O worker só muda ingresso ainda pendente: resposta que chega depois do cancelamento é registrada e não altera o status. O número do cartão não é gravado.

### Números do painel

Os seis números saem de um único comando SQL, a cada carregamento, sem contadores gravados. A receita soma o preço pago, copiado para cada ingresso no momento da compra.

### Avaliação separada da implementação

Quem implementa não avalia. Os relatórios registram um subagente de contexto vazio, que parte do `contract.md` e de um commit com a árvore limpa, sobe o produto, escreve os próprios roteiros e confere cada item por HTTP, navegador ou banco. A [skill do avaliador](.claude/skills/evaluator/SKILL.md) o proíbe de alterar código, testes, specs e contratos. Relatório não é editado: nova avaliação gera novo arquivo.

O contrato de cada feature entrou no git antes do código dela.

### Evento já iniciado não é vendido

É uma regra além do brief. O dono decidiu, em 2026-12-23, que evento cujo início já passou não é vendido: ele sai da vitrine e da listagem da API, e a compra responde 404. Gestão, check-in, painel, cancelamento e ingressos já vendidos continuam funcionando. A decisão está na Seção 6 do PRD.
