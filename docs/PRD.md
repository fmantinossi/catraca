# Catraca

> Títulos de seção em inglês por serem lidos pelas skills do projeto; o conteúdo é em português. As regras R01 a R13 e o contrato da API de parceiros, transcritos do brief da fundadora, estão na Seção 6 e são normativos.

## 1. Executive Summary

A Catraca vende ingressos para eventos pequenos: shows em bar, workshops e meetups. Organizadores criam, publicam, operam e cancelam os próprios eventos; participantes compram um ingresso por vez na vitrine; sistemas parceiros vendem os mesmos ingressos por uma API com contrato fixo.

O valor do produto é que as partes concordam entre si: a lotação vale para os dois canais de venda mesmo sob compras simultâneas, o cancelamento chega ao check-in, à API e ao painel, e o painel sempre reflete o estado dos ingressos.

O pagamento passa por um gateway externo assíncrono, simulado no modo padrão. A compra nasce pendente, ocupa vaga e é respondida na hora; a resposta do gateway chega segundos depois.

## 2. Problem and Opportunity

**The Problem**
- **Venda acima da lotação:** na primeira tentativa, um show de 100 lugares vendeu 112 ingressos num pico.
- **Cancelamento que não se propaga:** evento cancelado continuava deixando gente entrar.
- **Números errados:** o painel somava estorno como receita.

**The Opportunity**
- **Venda acima da lotação →** vagas contadas dentro de uma transação que trava o evento, igual para os dois canais (F03).
- **Cancelamento que não se propaga →** evento e ingressos mudam de estado na mesma transação, e todos os consumidores leem esse estado (F06).
- **Números errados →** painel calculado dos ingressos a cada leitura, com o preço pago gravado em cada um (F07).

## 3. Target Audience

**Primary Users**
- **Visitante:** não tem login; vê a vitrine; não acessa ingressos nem a área de organizador.
- **Participante:** cria a própria conta com nome, e-mail e senha; entra e sai; compra e vê os próprios ingressos.
- **Organizador:** conta criada só pela seed; cria e opera os próprios eventos; não vê eventos de outros.
- **Parceiro:** sistema externo; vende pela API; autentica-se com uma chave.

**Behavioral Profile**
- Recarrega a página para ver o estado novo; não espera atualização em tempo real.

## 4. Objectives

**Product Objectives**
- **Impedir** venda acima da lotação em qualquer canal.
- **Propagar** o cancelamento a todas as partes do produto.
- **Responder** à compra sem esperar o gateway.
- **Mostrar** no painel números iguais ao estado dos ingressos.

**Success Metrics**
- 30 compras simultâneas em evento de lotação 5 resultam em exatamente 5 aceitas e 25 recusadas, em 10 rodadas seguidas.
- 100% dos ingressos confirmados e pendentes mudam de status em até 10 segundos após o cancelamento.
- Cartão de final 0001 é confirmado em até 5 segundos.
- Os 6 números do painel batem com o estado dos ingressos em todas as conferências.

## 5. User Stories

### F01. Base e contas
- Como participante, quero criar conta, entrar e sair para comprar e consultar ingressos.
- Como organizador, quero entrar com a conta da seed para acessar a minha área.
- Como avaliador, quero subir, derrubar e verificar o projeto com um comando cada.

### F02. Eventos
- Como organizador, quero criar um evento em rascunho, editá-lo e publicá-lo.
- Como organizador, quero que só eu acesse a gestão dos meus eventos.
- Como visitante, quero ver os eventos à venda.

### F03. Compra e ingressos
- Como participante, quero comprar um ingresso com o meu cartão e receber resposta imediata.
- Como participante, quero ver evento, status e código dos meus ingressos.
- Como sistema, quero aplicar a resposta do gateway quando ela chegar, mesmo após reinício.

### F04. API de parceiros
- Como parceiro, quero listar eventos à venda, comprar e consultar ingressos.

### F05. Check-in
- Como organizador, quero informar um código e saber se a entrada está liberada.

### F06. Cancelamento
- Como organizador, quero cancelar um evento publicado e ter os ingressos estornados.

### F07. Painel
- Como organizador, quero ver as vendas dos dois canais, os check-ins e a receita do meu evento.

## 6. Functionalities

### Regras do brief

**Status do ingresso** (rótulo na interface, valor na API): pendente (`pending`), compra aguardando o gateway; confirmado (`confirmed`), gateway aprovou; recusado (`declined`), gateway recusou; cancelado (`cancelled`), estava pendente quando o evento foi cancelado; estornado (`refunded`), estava confirmado quando o evento foi cancelado. Check-in não é status: na API é o campo `checkedIn`.

- **R01.** Evento tem nome, data e hora de início, local, lotação (inteiro, mínimo 1) e preço (reais, maior que zero). O início precisa estar no futuro ao criar e ao editar.
- **R02.** Todo evento nasce rascunho. Só evento publicado e não cancelado aparece na vitrine e na listagem da API e aceita compras.
- **R03.** A lotação nunca fica menor que as vagas ocupadas (R05). Mudança de preço vale só para compras feitas depois dela.
- **R04.** Cada evento tem página de gestão com URL própria, onde o organizador edita, publica, cancela, faz check-in e vê o painel.
- **R05.** Vagas ocupadas = pendentes + confirmados. Vagas disponíveis = lotação − ocupadas; em evento cancelado, zero.
- **R06.** Cada compra é de um ingresso, na vitrine ou na API. Nasce pendente, já ocupa vaga e é respondida sem esperar o gateway.
- **R07.** Sem vaga, a compra é recusada: a vitrine exibe `Ingressos esgotados` e a API responde `sold_out`. As ocupadas nunca passam da lotação, nem com compras simultâneas.
- **R08.** Aprovado pelo gateway, o ingresso fica confirmado; recusado, fica recusado e libera a vaga.
- **R09.** Cada ingresso tem código único, usado no check-in. Em "Meus ingressos" o participante vê evento, status e código de cada ingresso que comprou.
- **R10.** Na página de gestão, o organizador informa um código. A primeira situação verdadeira, nesta ordem, define a mensagem: (1) código inexistente ou de outro evento: `Ingresso inválido para este evento`; (2) evento cancelado: `Evento cancelado`; (3) ingresso não confirmado: `Ingresso não confirmado`; (4) já passou pelo check-in: `Ingresso já utilizado`; (5) nenhuma: `Entrada liberada`. Em evento cancelado, `Evento cancelado` pode aparecer no lugar do campo.
- **R11.** O organizador pode cancelar evento publicado, de forma irreversível: sai da vitrine e da API, não vende, não é editado nem republicado. Em até 10 segundos, confirmados viram estornados e pendentes viram cancelados. Resposta tardia do gateway não muda nenhum deles.
- **R12.** O painel conta vendas da vitrine e da API: Confirmados (inclusive os que fizeram check-in); Pendentes; Check-ins (confirmados que fizeram check-in); Vagas disponíveis (R05); Receita (soma do valor pago pelos confirmados, ao preço vigente em cada compra); Estornados.
- **R13.** Cada organizador só vê e opera os próprios eventos, inclusive pelo endereço direto da gestão. Participante e visitante não acessam a área de organizador.

**Decisão do dono, além do brief (2026-12-23):** evento cujo início já passou não é vendido. Está à venda o evento publicado, não cancelado e com início no futuro; só ele aparece na vitrine e na listagem da API e aceita compras. Gestão, check-in, painel, cancelamento e ingressos já vendidos não mudam.

**Gateway simulado** (pelo final do cartão): `0001` aprova em 2 a 5 s; `0002` recusa em 2 a 5 s; `0003` aprova em 30 a 40 s; `0004` recusa em 30 a 40 s; qualquer outro recusa em 2 a 5 s. O cartão tem 16 dígitos; fora disso, a compra é rejeitada antes de criar o ingresso.

### F01. Base e contas
**Provides:**
- Sessão autenticada com identidade e papel do usuário (used by F02, F03)

**Capabilities:** cadastro com nome, e-mail único e senha de no mínimo 8 caracteres; login, logout; papéis participante e organizador; seed idempotente com dois organizadores e um participante; scripts de subir, derrubar e gates; ambiente isolado por worktree.

**Experience:** o cadastro cria sempre participante e já inicia a sessão. Visitante que abre a área de organizador vai para o login; participante recebe 403 sem dados.

**Error Handling:** e-mail já cadastrado, `E-mail já cadastrado`; credencial errada, `E-mail ou senha inválidos`, sem dizer qual; campo inválido, mensagem no formulário e nenhum registro criado.

### F02. Eventos
**Consumes:**
- F01: sessão com identidade e papel do usuário

**Provides:**
- Evento com id, nome, início, local, lotação, preço vigente e estado (rascunho, publicado, cancelado) (used by F03, F04, F05, F06, F07)
- Página de gestão com URL própria e acesso só do dono (used by F05, F06, F07)

**Capabilities:** criar, editar e publicar (R01, R02, R04); vitrine pública; preço em centavos inteiros; horário no fuso America/Sao_Paulo.

**Experience:** a área de organizador lista os próprios eventos e leva à gestão de cada um. A gestão de evento alheio ou inexistente responde 404, sem dado do evento.

**Error Handling:** início no passado, `A data de início precisa estar no futuro`; lotação ou preço inválidos, mensagem no campo; nenhuma alteração parcial é gravada.

### F03. Compra e ingressos
**Consumes:**
- F01: sessão com identidade e papel do usuário
- F02: evento com lotação, preço vigente e estado

**Provides:**
- Ingresso com id, código, evento, status, preço pago e marca de check-in (used by F04, F05, F06, F07)
- Operação de compra com controle de lotação, comum aos dois canais (used by F04)
- Contagem de vagas ocupadas e disponíveis (used by F04, F07)

**Capabilities:** compra (R06, R07); gateway simulado e assíncrono (R08); código único de 8 caracteres (R09); recusa de lotação abaixo das vagas ocupadas (R03).

**Experience:** o participante informa o cartão na página do evento e vai para "Meus ingressos", onde o ingresso aparece pendente e, ao recarregar, com o status novo. Visitante é levado ao login.

**Error Handling:** cartão sem 16 dígitos, `O cartão precisa ter 16 dígitos`, sem criar ingresso; sem vaga, `Ingressos esgotados`; lotação abaixo das ocupadas, `A lotação não pode ficar menor que as vagas ocupadas`; reinício do processo, a cobrança pendente é retomada.

### F04. API de parceiros
**Consumes:**
- F02: evento com id, nome, início, preço vigente e estado
- F03: ingresso, operação de compra e contagem de vagas disponíveis

**Provides:**
- Vendas do canal de parceiros, sem conta de participante (used by F07)

**Capabilities:** contrato fixo. Toda rota exige `X-Api-Key`; sem ela ou com chave inválida, `401 {"error":"unauthorized"}`. IDs são strings.
- `GET /api/partner/events` → `200` com lista de `{id, name, startsAt, priceCents, availableSeats}`; só eventos publicados e não cancelados; `startsAt` em ISO 8601 com fuso.
- `POST /api/partner/events/{eventId}/purchases` com `{buyerEmail, cardNumber}` → `202 {ticketId, code, status:"pending"}`. Erros, nesta ordem após a chave: `422 {"error":"invalid_request"}` para corpo inválido (campo faltando, e-mail mal formado ou cartão sem 16 dígitos); `404 {"error":"event_not_available"}` para evento inexistente, em rascunho ou cancelado; `409 {"error":"sold_out"}` sem vaga.
- `GET /api/partner/tickets/{ticketId}` → `200 {ticketId, code, eventId, status, checkedIn}`, de qualquer canal; inexistente, `404 {"error":"ticket_not_found"}`.

**Experience:** integração por linha de comando ou sistema; respostas sempre em JSON.

**Error Handling:** os cinco códigos de erro acima, sem outros formatos.

### F05. Check-in
**Consumes:**
- F02: evento com estado e página de gestão com acesso só do dono
- F03: ingresso com código, evento, status e marca de check-in

**Provides:**
- Marca de check-in gravada no ingresso (used by F07)

**Capabilities:** cinco situações em ordem fixa (R10); um ingresso entra uma única vez, mesmo com leituras simultâneas; código aceito sem diferenciar maiúsculas e com espaços nas pontas.

**Experience:** campo de código na gestão; a mensagem exata aparece na própria página.

**Error Handling:** as quatro mensagens de recusa de R10; código vazio conta como inválido.

### F06. Cancelamento
**Consumes:**
- F02: evento com estado publicado e página de gestão com acesso só do dono
- F03: ingressos com status

**Provides:**
- Evento cancelado e ingressos estornados ou cancelados (used by F07)

**Capabilities:** só evento publicado pode ser cancelado; irreversível; evento e ingressos mudam na mesma transação (R11).

**Experience:** botão na gestão com confirmação; depois, a página mostra que o evento está cancelado, sem formulário de edição, publicação ou cancelamento.

**Error Handling:** cancelar rascunho ou evento já cancelado é recusado com 409; editar ou publicar evento cancelado é recusado com 409, mesmo por requisição direta.

### F07. Painel
**Consumes:**
- F02: evento com lotação, estado e página de gestão com acesso só do dono
- F03: ingressos com status e preço pago; contagem de vagas disponíveis
- F04: vendas do canal de parceiros
- F05: marca de check-in gravada no ingresso
- F06: evento cancelado e ingressos estornados ou cancelados

**Capabilities:** seis números de R12, calculados dos ingressos a cada carregamento.

**Experience:** bloco na gestão com os rótulos Confirmados, Pendentes, Check-ins, Vagas disponíveis, Receita (formato `R$ 350,00`) e Estornados.

## 7. Out of Scope

- **Operação:** deploy e qualquer ambiente além do local.
- **Integrações:** gateway de pagamento real, e-mail e notificações.
- **Interface:** app mobile, critérios de qualidade visual e atualização em tempo real.
- **Contas:** cadastro de organizador pelo produto e recuperação de senha.
- **Ingressos:** mais de um por compra, mapa de assentos, cancelamento ou transferência pelo participante.
- **Fuso horário:** escolha de fuso por usuário ou evento.

## 8. Dependency Graph

| # | Feature | Priority | Dependencies |
|---|---------|----------|--------------|
| F01 | Base e contas | 1 | None |
| F02 | Eventos | 1 | F01 |
| F03 | Compra e ingressos | 1 | F01, F02 |
| F04 | API de parceiros | 1 | F02, F03 |
| F05 | Check-in | 1 | F02, F03 |
| F06 | Cancelamento | 1 | F02, F03 |
| F07 | Painel | 1 | F02, F03, F04, F05, F06 |

### Foundation Features
These features set up shared project infrastructure. In a greenfield project they must be implemented sequentially before or alongside any feature that depends on them:
- **F01 Base e contas** — esqueleto, Docker, banco, migrations, scripts, gates, seed, sessão e layout.

### Execution Waves
Features within the same wave can be built in parallel. A wave starts only after every feature in earlier waves is complete.

**Note:** When the "Foundation Features" part is present, foundation features cannot run in parallel in a greenfield project even if they appear together in a wave — they share scaffolding files and must be implemented sequentially until the base is in place.

- **Wave 1**: F01
- **Wave 2**: F02
- **Wave 3**: F03
- **Wave 4**: F04, F05, F06
- **Wave 5**: F07

### Priority levels
- **1** = Essential — product does not work without it
- **2** = Important — significant value addition
- **3** = Desirable — incremental improvement

```mermaid
graph TD
  F01[F01 Contas] --> F02[F02 Eventos]
  F01 --> F03[F03 Compra]
  F02 --> F03
  F02 --> F04[F04 API]
  F03 --> F04
  F02 --> F05[F05 Check-in]
  F03 --> F05
  F02 --> F06[F06 Cancelamento]
  F03 --> F06
  F02 --> F07[F07 Painel]
  F03 --> F07
  F04 --> F07
  F05 --> F07
  F06 --> F07
```

## 9. Acceptance Criteria

### F01. Base e contas
- **F01-AC1** Em um clone limpo, um único comando deixa o produto acessível com a seed carregada.
- **F01-AC2** O comando de derrubar encerra tudo que a subida iniciou, e subir de novo funciona, com as credenciais da seed válidas.
- **F01-AC3** O comando de gates roda testes automatizados e termina com sucesso, sem deixar containers rodando.
- **F01-AC4** Um visitante cria conta de participante com nome, e-mail e senha, sai e entra de novo; e-mail repetido ou credencial errada são rejeitados.
- **F01-AC5** Visitante e participante não acessam a área de organizador; organizador acessa (R13).
- **F01-AC6** O AGENTS.md da raiz tem os comandos de subir, derrubar e gates e o mapa dos artefatos, e o CLAUDE.md aponta para ele.

### F02. Eventos
- **F02-AC1** Criar evento com dados válidos gera um rascunho; nome ou local vazios, lotação menor que 1 ou não inteira, preço zero ou início no passado são rejeitados sem gravar (R01, R02).
- **F02-AC2** Editar aplica as mesmas validações, inclusive início no futuro (R01).
- **F02-AC3** Rascunho não aparece na vitrine; publicado aparece (R02).
- **F02-AC4** Cada evento tem página de gestão com URL própria, onde o dono edita e publica (R04).
- **F02-AC5** Outro organizador não vê o evento na lista nem pelo endereço direto, e não consegue editá-lo nem publicá-lo por requisição direta (R13).

### F03. Compra e ingressos
- **F03-AC1** A compra na vitrine responde sem esperar o gateway, nasce pendente e ocupa vaga (R05, R06).
- **F03-AC2** Com final 0001 o ingresso fica confirmado em até 5 segundos (R08).
- **F03-AC3** Com final 0002 ou outro não listado, fica recusado em até 5 segundos e a vaga é liberada (R05, R08).
- **F03-AC4** Finais 0003 e 0004 respondem entre 30 e 40 segundos, e o ingresso ocupa vaga até lá (R05, R08).
- **F03-AC5** Sem vaga, a vitrine exibe Ingressos esgotados e nenhum ingresso é criado (R07).
- **F03-AC6** Compras simultâneas nunca passam da lotação: 30 tentativas em lotação 5 criam exatamente 5 ingressos, em rodadas repetidas (R07).
- **F03-AC7** Reduzir a lotação abaixo das vagas ocupadas é rejeitado; aumentar é aceito (R03).
- **F03-AC8** Mudar o preço não altera o valor pago por ingressos já comprados (R03).
- **F03-AC9** "Meus ingressos" mostra evento, status e código único de cada ingresso do participante, e só os dele (R09).
- **F03-AC10** Cartão sem 16 dígitos é rejeitado sem criar ingresso.
- **F03-AC11** Reiniciar o produto com compra pendente não perde a resposta do gateway (R08).
- **F03-AC12** Evento publicado cujo início já passou sai da vitrine e recusa compra na vitrine, sem criar ingresso; a gestão e os ingressos já vendidos continuam funcionando.

### F04. API de parceiros
- **F04-AC1** Sem chave ou com chave inválida, as três rotas respondem 401 com unauthorized.
- **F04-AC2** A listagem traz só eventos publicados e não cancelados, com os campos do contrato e availableSeats conforme R05 (R02, R05).
- **F04-AC3** A compra responde 202 com ticketId, code e status pending (R06).
- **F04-AC4** Os erros da compra são verificados na ordem 422, 404 e 409, com os códigos do contrato (R02, R07).
- **F04-AC5** A consulta devolve ingresso de qualquer canal com os campos do contrato; inexistente responde 404 com ticket_not_found.
- **F04-AC6** Em duas rodadas com eventos novos de lotação 5, 30 compras simultâneas pela API resultam em exatamente 5 respostas 202 e 25 respostas 409 (R07).
- **F04-AC7** Evento publicado cujo início já passou não consta na listagem, e sua compra responde 404 com event_not_available.

### F05. Check-in
- **F05-AC1** Cada situação de R10 exibe a mensagem exata, na ordem da lista (R10).
- **F05-AC2** Leituras simultâneas do mesmo código liberam a entrada uma única vez (R10).
- **F05-AC3** Só o dono do evento faz check-in nele (R13).

### F06. Cancelamento
- **F06-AC1** O dono cancela evento publicado; rascunho ou já cancelado não pode ser cancelado (R11).
- **F06-AC2** Em até 10 segundos, confirmados ficam estornados e pendentes ficam cancelados (R11).
- **F06-AC3** Resposta do gateway posterior ao cancelamento não muda nenhum status (R11).
- **F06-AC4** Evento cancelado não pode ser editado nem republicado, nem por requisição direta (R11).
- **F06-AC5** Só o dono cancela o evento (R13).

### F07. Painel
- **F07-AC1** O painel mostra Confirmados, Pendentes, Check-ins, Vagas disponíveis, Receita e Estornados conforme R12 (R12).
- **F07-AC2** A receita soma o preço pago só dos confirmados, com o preço vigente em cada compra (R03, R12).
- **F07-AC3** Quem não é o dono não vê nenhum número do painel (R13).

### Cross-Feature Integration
- **X-F01-F02** A identidade e o papel da sessão de F01 determinam a posse em F02: evento criado pelo organizador A aparece só na área dele, e participante não cria evento (R13).
- **X-F01-F03** A conta criada em F01 compra em F03 e vê o ingresso em "Meus ingressos"; visitante é levado ao login e outro participante não vê o ingresso (R09).
- **X-F02-F03** Lotação, preço e estado definidos em F02 valem na compra de F03: rascunho não vende, a compra grava o preço vigente e a lotação editada muda as vagas (R02, R03, R05).
- **X-F02-F04** Publicar em F02 faz o evento aparecer na API com nome, preço e início corretos; rascunho não aparece e responde 404 na compra (R02).
- **X-F03-F04** Compra pela vitrine reduz availableSeats na API e seu ingresso é consultável por ela; compra pela API esgota a vitrine (R05, R07).
- **X-F02-F05** O check-in fica na página de gestão de F02, e o ingresso de um evento é inválido em outro (R04, R10).
- **X-F03-F05** O status que o gateway define em F03 decide o check-in: pendente e recusado não entram, confirmado entra (R08, R10).
- **X-F02-F06** Cancelar na gestão tira o evento da vitrine e zera as vagas disponíveis (R02, R05, R11).
- **X-F03-F06** O cancelamento muda os ingressos comprados em F03, "Meus ingressos" mostra estornado e cancelado, e nova compra é recusada (R09, R11).
- **X-F02-F07** O painel aparece na gestão de F02 e reflete a lotação editada (R04, R12).
- **X-F03-F07** Compra pendente, confirmada e recusada na vitrine muda Pendentes, Confirmados, Vagas disponíveis e Receita (R05, R08, R12).
- **X-F04-F07** Compras pela API entram no painel como as da vitrine (R06, R12).
- **X-F05-F07** Entrada liberada aumenta Check-ins em 1 sem alterar Confirmados; ingresso já utilizado não aumenta (R10, R12).
- **X-F06-F07** Após o cancelamento, o painel mostra zero em Confirmados, Pendentes, Check-ins e Vagas disponíveis, Receita R$ 0,00 e os estornados; o check-in dá Evento cancelado e a API responde 404 com event_not_available e não lista o evento (R10, R11, R12).
