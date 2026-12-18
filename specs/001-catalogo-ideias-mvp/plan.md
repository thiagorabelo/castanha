# Implementation Plan: Catálogo de Ideias de Inovação do TRE-PI — MVP

**Branch**: `001-catalogo-ideias-mvp` | **Date**: 2026-12-17 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-catalogo-ideias-mvp/spec.md`, mais a diretriz do
solicitante para o plano: *"as buscas de texto devem usar o full-text search nativo do
PostgreSQL, sem Elasticsearch por enquanto"*.

## Summary

O MVP é um catálogo interno de ideias de inovação. Servidores cadastram ideias (título,
descrição e anexos), recebem uma orientação assíncrona da IA via LiteLLM e publicam. A
comunidade vota com estrelas em um clique e comenta, sem ver o autor enquanto a votação está
aberta. O Laboratório faz a curadoria e a moderação, e a Gestão tem um painel e pode priorizar
ideias.

Abordagem técnica:

- **Backend**: Django 5.2 + Django Ninja (API REST em `/api/v1`), PostgreSQL 18 e Celery/Redis
  para a IA e os e-mails (com *outbox*).
- **IA**: framework Agno (`LiteLLMOpenAI`) conectado exclusivamente ao LiteLLM do TRE, sem
  memória, armazenamento, base de conhecimento nem telemetria. O Celery controla a fila e as
  novas tentativas.
- **Anexos**: object storage S3 (Silo). O tipo é verificado pelo conteúdo, os metadados são
  removidos no recebimento e a entrega passa pelo backend com cabeçalhos seguros.
- **Login**: OIDC com Keycloak, com sessão Django no backend.
- **Frontend**: Angular LTS + Tailwind, servido na mesma origem por nginx.
- **Busca**: **PostgreSQL full-text search** com uma configuração `pt_unaccent` (unaccent +
  stemmer português), uma coluna `tsvector` gerada com índice GIN e consulta por prefixo. Não
  há serviço de busca externo.

O anonimato do autor é aplicado por uma única política (`can_see_author`), usada por todos os
*serializers*, e-mails e pelo índice de busca. Uma suíte de testes dedicada a verifica.

## Technical Context

**Language/Version**: Python 3.14 (backend); TypeScript, Angular 22 LTS (frontend). Ver research
R9.

**Primary Dependencies**: Django ≥ 5.2.8, Django Ninja 1.8.0, Psycopg 3,
mozilla-django-oidc, Celery + Redis, django-storages/boto3, python-magic, Pillow, pikepdf,
pypdf, agno (acesso ao modelo, conectado só ao LiteLLM), django-environ; Angular, Tailwind CSS. A justificativa de
cada uma está em research ("Resumo das dependências novas").

**Storage**: PostgreSQL 18 (dados e **busca textual nativa**: `tsvector` + GIN + `unaccent`);
object storage S3 `pgsty/silo` (anexos); Redis (broker do Celery).

**Testing**: pytest + pytest-django + factory_boy (unit, integration, contract, anonymity,
performance); Vitest (Angular); Playwright + @axe-core/playwright (E2E e acessibilidade).
Tudo roda via Docker Compose.

**Target Platform**: contêineres Linux (Docker Compose no desenvolvimento e nos testes; o
OpenShift futuro não é detalhado aqui, conforme a constituição); navegadores desktop e mobile
atuais.

**Project Type**: aplicação web (API Django + SPA Angular).

**Performance Goals**: voto refletido em ≤ 1 s (SC-002); busca, ordenação e filtro em ≤ 2 s com
5.000 ideias (SC-009; meta interna de ≤ 300 ms no backend); 95% das avaliações da IA em ≤ 5 min
(SC-004); 95% dos e-mails em ≤ 5 min (SC-005).

**Constraints**:

- Zero vazamento de autoria (SC-006) e de dados pessoais à IA (SC-007).
- A IA nunca bloqueia o cadastro (SC-003).
- Anexos: tipo pelo conteúdo, metadados removidos e entrega como `attachment` + `nosniff` +
  CSP.
- eMAG e uso completo só com o teclado (SC-010).
- Configuração 100% por variáveis de ambiente.

**Scale/Scope**: cerca de 2 mil servidores (estimativa), até 5.000 ideias no horizonte do MVP,
6 jornadas, cerca de 10 telas (catálogo, ideia, cadastro e edição, minhas ideias, curadoria,
perfis, painel).

Não restou nenhum `NEEDS CLARIFICATION`: todas as incógnitas foram resolvidas em
[research.md](./research.md) (R1–R10).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio / Restrição | Como o plano atende | Situação |
|-----------------------|---------------------|----------|
| **I. TDD** | As tarefas terão testes antes da implementação. Há camadas definidas (unit, integration, contract, anonymity, E2E) e um stub da IA para testes determinísticos (R10). | ✅ |
| **II. A IA apenas orienta** | A avaliação é assíncrona (Celery), com a ideia salva antes. `FAILED` e `PENDING` não afetam status, visibilidade nem ordem. A ordenação nunca usa as notas da IA. Há um aviso em toda exibição (R4, contracts/ai-evaluation.md). | ✅ |
| **III. Avaliação imparcial** | Política única `can_see_author`. `author_revealed` nunca volta a `false`. A exceção vale só para o Laboratório. A Gestão não vê o autor. O índice de busca não contém o autor. Os e-mails a terceiros não recebem o autor no contexto. Há uma suíte `tests/anonymity` (R7, contracts/api.md, matriz de visibilidade). | ✅ |
| **IV. Pouco atrito e acessibilidade** | Os campos são só título, descrição e anexos. O voto é dado em 1 clique, sem confirmação. As estrelas são um `radiogroup` nativo. Há axe nos E2E e um roteiro manual eMAG (R9, quickstart §8). Nenhum campo ou passo novo foi criado além dos justificados na spec. | ✅ |
| **V. Segurança e LGPD** | O usuário guarda só `sub`, nome e e-mail. A IA recebe só título, descrição e anexos, montados por uma função única com teste de contrato. O Agno roda sem memória, sessões, base de conhecimento e telemetria (`AGNO_TELEMETRY=false` + `telemetry=False`). Anexos: lista de tipos permitidos por libmagic, recusa de HTML e SVG, limites, remoção de metadados antes de gravar, nomes aleatórios e cabeçalhos seguros (R5). Não há tokens no navegador (R2). | ✅ |
| **VI. Simplicidade** | Busca no PostgreSQL já existente, **sem Elasticsearch** (R1). Máquina de estados em Python puro, sem biblioteca (R6). Sem biblioteca de componentes de UI. O Agno é uma dependência maior que um cliente HTTP. Ele se justifica pela portabilidade de modelo e provedor (possível colaboração com outros tribunais) e é usado de forma mínima: só `Agent` + modelo, sem *tools*, memória, *teams* nem AgentOS. As novas tentativas ficam só no Celery (R4). As dependências novas estão justificadas uma a uma (research, tabela final). ADRs em `docs/adr/`. | ✅ |
| Backend Python 3.14 / Django ≥ 5.2.8 / Ninja 1.8.0 / PG 18 / Psycopg 3 | Adotado. | ✅ |
| Celery + Redis só para assincronia real | Só para a IA, os e-mails e as rotinas de reenvio e recuperação. | ✅ |
| Object storage Silo + `pgsty/mc` na tag fixada | Serviços `silo` e `mc` no Compose, com `RELEASE.2026-12-16T00-00-00Z`. | ✅ |
| Angular LTS + Tailwind | Angular 22 (LTS; confirmar no início) + Tailwind. | ✅ |
| Keycloak 24.0.4, realm TRE-PI, sem cadastro local | `mozilla-django-oidc`, sem senha local. Keycloak 24.0.4 no Compose de dev. | ✅ |
| IA só via LiteLLM interno; modelo configurável | Agno com `LiteLLMOpenAI` (`base_url` = LiteLLM, `id` = `AI_MODEL`), sempre passado explicitamente, para que o modelo padrão da OpenAI do Agno nunca seja usado. `OPENAI_API_KEY` não é definida nos contêineres. Testes verificam a classe do modelo e o `base_url`. Usar provedores fora do LiteLLM exigiria uma emenda à constituição (R4). | ✅ |
| Docker Compose para dev e testes | Todos os serviços em contêineres; os testes rodam via `docker compose run`. | ✅ |
| Deploy OpenShift não detalhado | Só contêineres e variáveis de ambiente. Nada específico do Compose dentro das imagens. | ✅ |
| Idioma | Interface e docs em pt-BR; código em inglês. | ✅ |

**Resultado do gate (pré-pesquisa)**: aprovado, sem violações.

**Reavaliação pós-design (Fase 1)**: aprovado. O data model, os contratos e o quickstart não
introduziram violações. Há dois pontos de atenção para a revisão de código, ambos já cobertos
por testes planejados:

1. O endpoint de download de anexo é o único caminho de entrega, para garantir o nome por
   usuário, a permissão e os cabeçalhos. Nenhuma URL pré-assinada pode ser exposta ao
   navegador.
2. Um usuário com os perfis Laboratório e Gestão prioriza a partir de "Em avaliação" com
   `as_role=MANAGEMENT`. O registro grava o papel efetivo (FR-087). Os testes da máquina de
   estados cobrem a combinação.

## Project Structure

### Documentation (this feature)

```text
specs/001-catalogo-ideias-mvp/
├── plan.md              # Este arquivo
├── research.md          # Fase 0 — decisões R1–R10 (R1 = busca PostgreSQL FTS)
├── data-model.md        # Fase 1 — entidades, máquina de estados, índices
├── quickstart.md        # Fase 1 — ambiente e roteiro de validação
├── contracts/
│   ├── api.md           # API REST /api/v1 + matriz de visibilidade do autor
│   ├── ai-evaluation.md # Integração com o LiteLLM (entrada permitida, schema de saída)
│   └── notifications.md # Catálogo de e-mails e regras de anonimato
├── checklists/
│   └── requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks — não criado aqui)
```

### Source Code (repository root)

```text
compose.yaml                 # backend, worker, beat, frontend, db, redis, silo, mc,
                             # keycloak, mailpit, ai-stub; perfil "test": frontend-test, e2e
.env.example
README.md
docs/adr/                    # 0001-busca-postgresql-fts.md, 0002-sessao-oidc-backend.md, 000N-agno-litellm.md, ...
infra/
├── keycloak/                # realm TRE-PI de desenvolvimento (import)
├── nginx/                   # conf do contêiner frontend (SPA + proxy /api, /oidc, /admin)
└── ai-stub/                 # servidor falso OpenAI-compatível (dev/testes)

backend/
├── pyproject.toml           # uv
├── uv.lock
├── Dockerfile
├── manage.py
├── config/                  # settings (django-environ), urls, celery.py, wsgi.py
├── apps/
│   ├── accounts/            # User, RoleGrant, backend OIDC, bootstrap do Laboratório, API de perfis
│   ├── ideas/               # Idea, StatusChange, lifecycle.py (máquina de estados),
│   │                        # search.py (FTS pt_unaccent), policies.py (can_see_author), API
│   ├── attachments/         # Attachment, validação por conteúdo, limpeza, storage, download
│   ├── ai_evaluation/       # AIEvaluation, payload.py, prompts.py, client.py (único uso do Agno), tasks.py
│   ├── community/           # Vote, Comment, serviços e API
│   ├── curation/            # ModerationAction, ocultar/restaurar, API de transições
│   ├── dashboard/           # consultas do painel e API
│   └── notifications/       # Notification (outbox), templates de e-mail, tasks.py
├── templates/emails/
└── tests/
    ├── unit/
    ├── integration/         # inclui test_search_fts.py (acentos, stemming, prefixo, stopwords)
    ├── contract/            # OpenAPI × contracts/api.md; payload da IA
    ├── anonymity/           # SC-006: todas as rotas e e-mails
    └── performance/         # SC-009 com 5.000 ideias (seed_ideas)

frontend/
├── package.json
├── Dockerfile               # build → nginx
├── angular.json
├── src/app/
│   ├── core/                # auth (sessão/me), http (CSRF, erros), guards por perfil
│   ├── shared/              # star-rating, confirm-dialog, file-upload, ai-disclaimer
│   └── features/
│       ├── catalog/         # lista, busca, ordenação, filtro
│       ├── idea/            # página da ideia, votos, comentários
│       ├── idea-editor/     # cadastro/edição de rascunho, anexos, avaliação da IA
│       ├── my-ideas/
│       ├── curation/        # transições, reversão, moderação, histórico
│       ├── roles/           # Laboratório e Gestão
│       └── dashboard/       # painel da Gestão
└── e2e/                     # Playwright + axe (tag @a11y)
```

**Structure Decision**: uma aplicação web com dois projetos, `backend/` (Django, um app por
área de domínio) e `frontend/` (Angular, por *feature*). A infraestrutura de desenvolvimento
fica em `infra/` e é orquestrada por `compose.yaml` na raiz. A busca textual vive em
`backend/apps/ideas/search.py` e na migração que cria a configuração `pt_unaccent`, sem
serviço próprio.

## Complexity Tracking

Não há violações da constituição a justificar. As dependências e os serviços adicionais
(Celery, Agno, nginx, bibliotecas de anexos e OIDC) estão justificados na tabela final de
[research.md](./research.md), como exige o Princípio VI. A opção por **não** usar Elasticsearch
está registrada em research R1 e será formalizada no ADR `0001-busca-postgresql-fts`.
