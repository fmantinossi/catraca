# Spec: F06 Cancelamento

## 1. Technical Overview
Cancelamento irreversível do evento, com efeito imediato sobre os ingressos.

**Included:** ação de cancelar, mudança dos ingressos, seção na gestão.
**Excluded:** estorno real no gateway, aviso ao comprador, cancelamento pelo participante.

## 2. Architecture Impact
- `Event.cancel()`; `usecase/event/cancel_event`; handler, rota e seção próprios; `compose_cancel.py`. Sem migration.

## 3. Technical Decisions
- **Uma transação:** trava o evento, muda o estado e, em seguida, os ingressos: `confirmed` para `refunded` e `pending` para `cancelled`. Atende os 10 segundos de R11 sem processo em segundo plano.
- **Corridas:** compra e resposta do gateway travam o mesmo evento. Compra anterior ao cancelamento é alcançada por ele; posterior encontra o evento cancelado. Resposta posterior encontra ingresso que não está `pending` e só encerra a cobrança.
- **Check-in preservado:** ingresso estornado mantém `checked_in_at` como histórico; F07 conta check-ins só entre confirmados.
- **Confirmação:** etapa explícita na gestão antes de cancelar, sem depender de JavaScript.

## 4. Component Overview
- Atualização em lote dos ingressos no repositório, coerente com `Ticket.cancel` e `Ticket.refund`.

## 5. API Contracts
- `POST /organizador/eventos/{id}/cancelar` → 303 para a gestão; rascunho ou já cancelado 409; alheio 404; participante 403; visitante 303 para `/entrar`.

## 6. Data Model
Sem mudanças: usa os estados criados em F02 e F03.

## 7. Testing Strategy
Unidade para transições; integração em Postgres real para corridas entre cancelamento, compra e resposta do gateway, repetidas.
