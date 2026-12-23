# Implementation Plan: F02 Eventos

### Stage 1: Domínio e persistência
1. Entidade, objetos de valor e erros de evento.
2. Migration, repositório com leitura travada, consultas e fakes.

### Stage 2: Casos de uso
1. Criar, editar, publicar com posse e relógio injetado.
2. Listas e detalhes da área de organizador e da vitrine.

### Stage 3: Interface
1. Formulários de criação e edição com erros por campo e valores preservados.
2. Lista própria e página de gestão com parciais por feature.
3. Vitrine e página pública do evento.

### Stage 4: Verificação
1. Testes de posse por requisição direta e cenário Playwright da F02.
