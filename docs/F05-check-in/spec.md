# Spec: F05 Check-in

## 1. Technical Overview
Seção da página de gestão que recebe um código e responde uma das cinco mensagens de R10.

**Included:** ação de check-in, mensagens, seção na gestão.
**Excluded:** cancelar evento (F06), contagem de check-ins (F07), leitura por câmera, desfazer check-in.

## 2. Architecture Impact
- `usecase/ticket/check_in_ticket`; handler e rota próprios; template de seção em `templates/organizer/manage/`; `compose_check_in.py`. Sem migration.

## 3. Technical Decisions
- **Ordem de R10 em um só lugar:** o caso de uso avalia as situações na ordem do brief e devolve o resultado; o handler só traduz em texto.
- **Concorrência:** trava o evento e depois o ingresso, pela ordem de locks do projeto; a segunda leitura espera e vê a marca da primeira.
- **Código:** espaços nas pontas removidos e letras em maiúsculas. Vazio ou fora do formato conta como inválido.
- **Posse:** evento alheio responde 404 antes de qualquer situação de R10.
- **Evento cancelado:** a seção mostra `Evento cancelado` no lugar do campo; o POST direto continua seguindo a ordem de R10.

## 4. Component Overview
- `Ticket.check_in(now)` (F03) grava `checked_in_at`; resultado `CheckInResult` com cinco valores.

## 5. API Contracts
- `POST /organizador/eventos/{id}/check-in` (`code`) → página de gestão com a mensagem; 200 em `Entrada liberada`, 409 ou 422 nas recusas; alheio 404; participante 403; visitante 303 para `/entrar`.

## 6. Data Model
Sem mudanças: usa `tickets.checked_in_at`, criado em F03.

## 7. Testing Strategy
Unidade para cada situação e para os pares em que a ordem decide; integração com 20 leituras simultâneas em Postgres real.
