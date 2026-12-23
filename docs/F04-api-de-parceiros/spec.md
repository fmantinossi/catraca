# Spec: F04 API de parceiros

## 1. Technical Overview
Três rotas JSON de contrato fixo sobre eventos e ingressos já existentes. Nenhuma regra de venda é duplicada: a compra usa o mesmo caso de uso da vitrine.

**Included:** autenticação por chave, listagem, compra, consulta, códigos de erro.
**Excluded:** emissão de chaves, limites de uso, conta de participante vinculada.

## 2. Architecture Impact
- `infra/http/partner/` com handlers e rotas; `compose_partner.py`. Sem migration e sem alteração em telas.

## 3. Technical Decisions
- **Chave:** `PARTNER_API_KEY`, lida em `config/env.py`, com valor de desenvolvimento no Compose; comparação em tempo constante. A verificação vem antes de ler o corpo e vale para qualquer rota sob `/api/partner`.
- **Corpo:** o handler interpreta o JSON; o framework não valida antes, para que a ordem 401, 422, 404, 409 seja nossa. `cardNumber` precisa ser texto com 16 dígitos ASCII. Campos extras são ignorados.
- **Tradução de erros:** própria da API, em `{"error": código}`; os erros HTML da web não vazam para ela.
- **À venda:** mesma definição da vitrine (F03): publicado, não cancelado e com início no futuro. Evento já iniciado não é listado e a compra responde `event_not_available`.
- **Listagem:** devolve todos os eventos à venda, sem paginação visível, pois o contrato não a prevê; vagas calculadas em uma única consulta agregada.
- **`startsAt`:** ISO 8601 com o deslocamento de America/Sao_Paulo.

## 4. Component Overview
- Casos de uso de leitura: `list_partner_events`, `get_partner_ticket`. Compra: `purchase_ticket` (F03).

## 5. API Contracts
Conforme a Seção 6 do PRD, F04, sem variações.

## 6. Data Model
Sem mudanças. A compra grava `buyer_email` e deixa `buyer_user_id` nulo.

## 7. Testing Strategy
Integração em Postgres real para cada rota, erro e ordem; rajada de 30 compras simultâneas por HTTP em eventos novos.
