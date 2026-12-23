# Implementation Plan: F03 Compra e ingressos

### Stage 1: Domínio e persistência
1. Ingresso, código, cartão, cobrança e transições de status.
2. Migration única com ingressos e cobranças; repositórios com leitura travada, contagem de vagas e fakes.

### Stage 2: Compra
1. Caso de uso de compra com lock, preço vigente e cobrança na mesma transação.
2. Redução de lotação na edição de evento, sob o mesmo lock.
3. Testes de concorrência em Postgres real.

### Stage 3: Gateway simulado
1. Resultado e atraso pelo final do cartão.
2. Worker, aplicação da resposta e serviço no Compose.

### Stage 4: Interface
1. Compra na página do evento, esgotado na vitrine, "Meus ingressos".
2. Cenário Playwright da F03.
