# Spec: F03 Compra e ingressos

## 1. Technical Overview
Compra de um ingresso com lotação garantida sob concorrência, gateway simulado assíncrono e "Meus ingressos".

**Included:** ingresso, cobrança, compra pela vitrine, worker, vagas, regra de redução da lotação, "Meus ingressos".
**Excluded:** rotas da API (F04), ação de check-in (F05), ação de cancelar (F06), painel (F07). O esquema já nasce com tudo que essas features gravam: os cinco status e `checked_in_at`. A wave 4 não cria migrations.

## 2. Architecture Impact
- Pastas `ticket/` nas camadas; `domain/payment` com a interface do gateway; `infra/gateway/simulated_payment_gateway.py`; `src/worker.py`; serviço `worker` no Compose.
- F02: `edit_event` passa a conferir as vagas ocupadas.

## 3. Technical Decisions
- **Lotação (R07):** a compra abre transação, trava a linha do evento com `SELECT ... FOR UPDATE`, conta `pending` + `confirmed` e só então insere. A contagem ocorre depois do lock, em comando separado, para que READ COMMITTED enxergue o que a transação anterior gravou. Toda escrita que afeta vagas usa o mesmo lock: compra, edição de lotação, resposta do gateway e cancelamento.
- **Ordem de locks:** evento, depois ingresso. Quem parte do ingresso lê o `event_id` sem lock, trava o evento e relê o ingresso travado.
- **Caso de uso único:** `purchase_ticket` recebe evento, cartão, e-mail do comprador e, opcionalmente, id do participante. F04 usa a mesma classe. Ordem: formato do cartão, evento disponível, vaga.
- **À venda:** publicado, não cancelado e com início maior que o relógio injetado. A vitrine, a página pública e a compra usam a mesma definição; na compra, ela é conferida com o evento travado. Evento já iniciado responde como indisponível (404). Gestão, resposta do gateway e "Meus ingressos" não dependem dela.
- **Preço:** `price_paid_cents` é copiado do evento travado.
- **Gateway assíncrono:** ingresso e cobrança são gravados na mesma transação e a resposta sai logo após o commit. O número do cartão não é gravado: só o resultado previsto pelo simulador e o vencimento (`due_at`).
- **Atrasos:** rápidos sorteados em 2,0 a 4,0 s e lentos em 31 a 38 s, dentro das faixas do brief e com folga para o processamento. `GATEWAY_DELAY_SCALE` (padrão 1) existe só para testes.
- **Worker:** processo próprio; a cada 200 ms aplica as cobranças vencidas, uma transação por cobrança. Erro em uma não para o laço nem bloqueia as demais. Parar e subir retoma do banco.
- **Aplicar resposta (R08, R11):** trava evento e ingresso; só muda ingresso ainda `pending`; marca a cobrança como processada em qualquer caso.
- **Código (R09):** 8 caracteres de alfabeto sem ambíguos (sem 0, O, 1, I, L), gerado com `secrets`, com `UNIQUE` no banco e nova tentativa em colisão.
- **Pool de conexões:** dimensionado para a rajada de 30 compras sem erro 5xx.

## 4. Component Overview
- Domínio: `Ticket` (`create`, `restore`, `confirm`, `decline`, `cancel`, `refund`, `check_in`), `TicketId`, `TicketCode`, `TicketStatus`, `CardNumber`; `PaymentGateway`.
- Casos de uso: `purchase_ticket`, `settle_charge`, `list_my_tickets`.
- Consulta `count_occupied(event_id)`, usada na compra, na edição, na vitrine e por F04 e F07.

## 5. API Contracts
- `POST /eventos/{id}/comprar` (`card_number`) → 303 para `/meus-ingressos`; cartão inválido 422; sem vaga 409 com `Ingressos esgotados`; evento indisponível 404; visitante 303 para `/entrar`; organizador 403.
- `GET /meus-ingressos` → participante; visitante 303 para `/entrar`.
- `GET /` e `GET /eventos/{id}` passam a mostrar vagas disponíveis e, sem vaga, `Ingressos esgotados` no lugar da compra.

## 6. Data Model
- `tickets(id, event_id FK, buyer_user_id FK nulo, buyer_email, code UNIQUE, status, price_paid_cents, checked_in_at nulo, created_at)`, índice `(event_id, status)`.
- `charges(id, ticket_id FK UNIQUE, outcome, due_at, settled_at nulo)`, índice parcial por `due_at` onde `settled_at` é nulo.

## 7. Testing Strategy
Unidade para transições e cartão; integração em Postgres real com 30 compras simultâneas em threads e conexões distintas, repetidas em 10 eventos, e corridas entre compra e redução de lotação e entre resposta do gateway e nova compra. O teste de concorrência precisa falhar quando o lock é removido, conferido uma vez e relatado.
