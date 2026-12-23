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
