# Spec: F02 Eventos

## 1. Technical Overview
Ciclo de vida do evento (rascunho, publicado, cancelado), vitrine pública e página de gestão do dono.

**Included:** criar, editar, publicar, listar, vitrine, página do evento, gestão com URL própria, posse.
**Excluded:** compra e validação da lotação contra vagas ocupadas (F03); ação de cancelar (F06); check-in (F05); painel (F07). O estado `cancelled` já existe no domínio e no banco, e editar ou publicar evento cancelado já é recusado.

## 2. Architecture Impact
- Novas pastas `event/` em `domain`, `usecase`, `infra/repository`, `infra/queries`, `infra/http`.
- `templates/organizer/event_manage.html` inclui, em ordem, parciais próprias por feature em `templates/organizer/manage/`, para que F05, F06 e F07 acrescentem arquivos sem editar os mesmos trechos.

## 3. Technical Decisions
- **Posse:** todo caso de uso de gestão recebe `actor_id`. Evento alheio e inexistente produzem o mesmo 404, para não revelar existência.
- **Escrita:** editar e publicar abrem transação e carregam o evento com `FOR UPDATE`.
- **Preço:** o formulário aceita `100`, `100,00`, `100.00` e `1.234,56`; é convertido sem ponto flutuante para centavos. Mais de duas casas decimais é inválido.
- **Início:** campo `datetime-local` interpretado em America/Sao_Paulo; precisa ser maior que o relógio atual, injetado nos casos de uso.
- **Lotação:** inteiro entre 1 e 1.000.000, limite que evita estouro no banco. Preço até R$ 1.000.000,00 pelo mesmo motivo.
- **Publicar:** só rascunho com início no futuro. Publicar evento já publicado responde 409.
- **Banco:** `CHECK` para lotação ≥ 1, preço > 0 e estado válido.
- **Vitrine:** eventos publicados, por data de início. Página pública do evento em rascunho ou cancelado responde 404.

## 4. Component Overview
- Domínio: `Event` (`create`, `restore`, `edit`, `publish`), `EventId`, `EventStatus`, `Capacity`, `Price`.
- Casos de uso: `create_event`, `edit_event`, `publish_event`, `list_organizer_events`, `get_managed_event`, `list_storefront_events`, `get_storefront_event`.

## 5. API Contracts
- `GET /` vitrine; `GET /eventos/{id}` página pública.
- `GET /organizador` lista própria; `GET /organizador/eventos/novo`; `POST /organizador/eventos` (`name`, `starts_at`, `venue`, `capacity`, `price`) → 303 para a gestão.
- `GET /organizador/eventos/{id}` gestão; `POST /organizador/eventos/{id}/editar`; `POST /organizador/eventos/{id}/publicar` → 303 para a gestão.
- Erros: validação 422 com mensagem e valores digitados; estado inválido 409; alheio ou inexistente 404; visitante 303 para `/entrar`; participante 403.

## 6. Data Model
- `events(id, organizer_id FK, name, venue, starts_at, capacity, price_cents, status, created_at)`, índices por `organizer_id` e por `(status, starts_at)`.

## 7. Testing Strategy
Unidade para `Event`, preço e datas; casos de uso com fakes; integração para repositório, posse e rotas em Postgres real.
