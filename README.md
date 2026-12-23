# Catraca

Venda de ingressos para eventos pequenos: vitrine para participantes, gestão para organizadores e API para parceiros.

## Subir

É preciso ter Docker em execução e Git. Não há configuração a fazer.

```sh
./scripts/start.sh
```

O produto abre em <http://localhost:8080>. Se a porta estiver ocupada, escolha outra: `CATRACA_PORT=8200 ./scripts/start.sh`.

| Conta | Papel | Senha |
|---|---|---|
| `organizador.a@catraca.test` | Organizador | `catraca123` |
| `organizador.b@catraca.test` | Organizador | `catraca123` |
| `participante@catraca.test` | Participante | `catraca123` |

Contas de participante também podem ser criadas em `/cadastro`.

## API de parceiros

| | |
|---|---|
| Endereço (`$API`) | `http://localhost:8080` |
| Chave (`$KEY`), no cabeçalho `X-Api-Key` | `catraca-parceiro-dev` |

A chave é de desenvolvimento. Para usar outra: `PARTNER_API_KEY=outra-chave ./scripts/start.sh`.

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

## Derrubar

```sh
./scripts/stop.sh           # mantém os dados
./scripts/stop.sh --clean   # apaga também o banco
```

## Verificar

```sh
./scripts/run-gates.sh      # tipos, lint, arquitetura e testes
./tests/e2e/run.sh          # fluxos no navegador, com o produto no ar
```

O que já está implementado aparece em [docs/prd_progress.json](docs/prd_progress.json). O guia de desenvolvimento e o mapa do repositório estão em [AGENTS.md](AGENTS.md).
