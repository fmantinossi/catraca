# Spec: F07 Painel

## 1. Technical Overview
Seis números do evento na página de gestão, calculados dos ingressos a cada carregamento. A feature também comprova os encontros entre F04, F05 e F06, que foram construídas em paralelo.

**Included:** consulta agregada, seção na gestão, verificação integrada.
**Excluded:** gráficos, exportação, painel entre eventos, atualização em tempo real.

## 2. Architecture Impact
- Consulta de painel em `ticket_queries`; `usecase/event/get_event_dashboard`; seção própria, a primeira da gestão. Sem migration e sem contadores.

## 3. Technical Decisions
- **Uma consulta:** todos os números saem do mesmo comando SQL, para não misturar instantes diferentes.
- **Receita:** soma de `price_paid_cents` dos `confirmed`; estornado, pendente e recusado não entram.
- **Check-ins:** só `confirmed` com `checked_in_at` preenchido.
- **Vagas disponíveis:** mesma definição de R05 usada na compra; zero em evento cancelado.
- **Canais:** não há filtro por canal; a venda da API é um ingresso como outro.

## 4. Component Overview
- `EventDashboard` (DTO) com os seis números; formatação `R$ 1.234,56` só no template.

## 5. API Contracts
- Sem rota nova: faz parte de `GET /organizador/eventos/{id}`.

## 6. Data Model
Sem mudanças.

## 7. Testing Strategy
Integração em Postgres real com todos os status misturados e eventos vizinhos; roteiro completo do Fluxo do avaliador automatizado em `tests/e2e/`.
