# Implementation Plan: Catálogo de Ideias de Inovação do TRE-PI — MVP

**Branch**: `001-catalogo-ideias-mvp` | **Date**: 2026-12-17 (atualizado em 2026-12-22) | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-catalogo-ideias-mvp/spec.md`, mais a diretriz do
solicitante para o plano: *"as buscas de texto devem usar o full-text search nativo do
PostgreSQL, sem Elasticsearch por enquanto"*. Atualizado com as clarificações de 2026-12-18, 2026-12-21 e 2026-12-22 e a
constituição 1.6.0 (research R2, R11–R14).

## Summary

O MVP é um catálogo interno de ideias de inovação. Servidores cadastram ideias (título,
descrição e anexos), recebem, se pedirem, uma orientação assíncrona da IA via LiteLLM e publicam. A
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
- **Login**: OIDC com o Keycloak do TRE-PI (realm TRE-PI), o único provedor, restrito aos domínios
  institucionais (ADR 0007). A sessão é do Django, de no máximo 8 horas
  (R2). "Sair" passa por uma tela de confirmação e encerra também a sessão do Keycloak (R2). O
  cliente segue o padrão do realm de produção e recebe CPF e vínculo no ID token, guardados só na
  sessão; trocas de e-mail são registradas; o Keycloak local imita o de produção (R2, ADR 0009).
- **Frontend**: Angular LTS + Tailwind, servido na mesma origem por nginx.
- **Busca**: **PostgreSQL full-text search** com uma configuração `pt_unaccent` (unaccent +
  stemmer português), uma coluna `tsvector` gerada com índice GIN e consulta por prefixo. Não
  há serviço de busca externo.

- **Painel de emergência**: Django admin em `/admin/`, só para pessoas da TI listadas na
  configuração, com login OIDC e registro de cada alteração (R11).
- **Privacidade**: página `/privacidade`, avisos no contexto, e-mails e recusas de acesso apagados após 90 dias e logs
  sem dados pessoais diretos nem conteúdo (R14).

O anonimato do autor é aplicado por uma única política (`can_see_author`), usada por todos os
*serializers* e e-mails; o índice de busca não contém o autor. A única exceção é o painel de
emergência. Uma suíte de testes dedicada verifica a política.

## Technical Context

**Language/Version**: Python 3.14 (backend); TypeScript, Angular 21 LTS (frontend). Ver research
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

- Zero vazamento de autoria (SC-006) e nenhum dado pessoal acrescentado pelo sistema ao que vai à
  IA (SC-007).
- A IA nunca bloqueia o cadastro (SC-003).
- Anexos: tipo pelo conteúdo, metadados removidos (ou envio recusado, FR-028) e entrega como `attachment` + `nosniff` +
  CSP.
- eMAG e uso completo só com o teclado (SC-010).
- Configuração 100% por variáveis de ambiente. Sem `OIDC_ALLOWED_DOMAINS` ou sem os endereços e
  credenciais do Keycloak, a aplicação não inicia.

**Scale/Scope**: cerca de 2 mil servidores (estimativa), até 5.000 ideias no horizonte do MVP,
6 jornadas, cerca de 10 telas (catálogo, ideia, cadastro e edição, minhas ideias, curadoria,
perfis, painel, página inicial, saída).

Não restou nenhum `NEEDS CLARIFICATION`: todas as incógnitas foram resolvidas em
[research.md](./research.md) (R1–R14).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Verificado contra a constituição **1.6.0**, de novo em 2026-12-21, com a nova saída e a página inicial, e em 2026-12-22, com o padrão do Keycloak de produção (ADR 0009).

| Princípio / Restrição | Como o plano atende | Situação |
|-----------------------|---------------------|----------|
| **I. TDD** | As tarefas terão testes antes da implementação. Há camadas definidas (unit, integration, contract, anonymity, E2E) e um stub da IA para testes determinísticos (R10). | ✅ |
| **II. A IA apenas orienta** | A avaliação é assíncrona (Celery), com a ideia salva antes. `FAILED` e `PENDING` não afetam status, visibilidade nem ordem. A ordenação nunca usa as notas da IA. Há um aviso em toda exibição (R4, contracts/ai-evaluation.md). | ✅ |
| **III. Avaliação imparcial** | Política única `can_see_author`. `author_revealed` nunca volta a `false`. Há só duas exceções: o Laboratório e o painel de emergência da TI. O painel tem acesso por configuração, login OIDC e registro das alterações, e os perfis Laboratório e Gestão não dão acesso a ele (R11). Ex-membros do Laboratório não votam em ideias publicadas até a sua saída, e a TI com acesso ao painel não vota (R12). A Gestão não vê o autor. O índice de busca não contém o autor. Os e-mails a terceiros não recebem o autor no contexto. Há uma suíte `tests/anonymity` (R7, contracts/api.md, matriz de visibilidade). | ✅ |
| **IV. Pouco atrito e acessibilidade** | Os campos são só título, descrição e anexos. O voto é dado em 1 clique, sem confirmação. As estrelas são um `radiogroup` nativo. Há axe nos E2E e um roteiro manual eMAG (R9, quickstart §8). Todo campo ou passo está justificado na spec ("Justificativa dos campos e passos"), inclusive a página inicial e a confirmação de saída; o aviso de dados pessoais é fixo e não exige clique (R14). | ✅ |
| **V. Segurança e LGPD** | O usuário guarda só os identificadores da conta institucional (`sub` e login), nome e e-mail, sem último acesso (R2). Contas de fora dos domínios são recusadas, e só o e-mail, a data e a hora ficam registrados, visíveis apenas à TI e apagados após 90 dias (R2, FR-107). E-mails são apagados após 90 dias, arquivos excluídos saem do storage, logs não têm nome, e-mail nem conteúdo, e uma página de privacidade informa os servidores (R14). O LiteLLM repassa o conteúdo a um provedor externo: os servidores são avisados, o envio só ocorre a pedido do autor (FR-015), e a IA vem desligada até a confirmação das garantias (R4, FR-105). A IA recebe só título, descrição e anexos, montados por uma função única com teste de contrato. O Agno roda sem memória, sessões, base de conhecimento e telemetria (`AGNO_TELEMETRY=false` + `telemetry=False`). Anexos: lista de tipos permitidos por libmagic, recusa de HTML e SVG, limites, remoção de metadados antes de gravar, com recusa se ela falhar (R13), nomes aleatórios e cabeçalhos seguros (R5). O JavaScript nunca recebe tokens. O ID token, com nome, e-mail, CPF, vínculo e outros dados do perfil (padrão do realm), fica na sessão do servidor só para encerrar a sessão do Keycloak, nunca aparece em tela, painel ou log, passa pelo navegador apenas no redirecionamento da saída e é apagado ao sair, ao desativar a pessoa, ao liberar o e-mail, ao eliminar os dados ou pela limpeza diária das sessões expiradas (R2, FR-111). O CPF e o vínculo enviados pelo Keycloak seguem a exceção do Princípio V (1.6.0): guardados só no ID token da sessão, para a saída. O impacto na proteção de dados está no ADR 0009. Trocas de e-mail ficam registradas só com a pessoa e a data (R2). | ✅ |
| **VI. Simplicidade** | Um só provedor de login (Keycloak), com um só módulo e uma só biblioteca, sem regras por provedor; a troca de provedor fica fora do MVP (R2, ADR 0007). Busca no PostgreSQL já existente, **sem Elasticsearch** (R1). Máquina de estados em Python puro, sem biblioteca (R6). Sem biblioteca de componentes de UI. O painel de emergência é o admin do próprio Django, com o `LogEntry` nativo, sem dependência nova (R11). O Agno é uma dependência maior que um cliente HTTP. Ele se justifica pela portabilidade de modelo e provedor (possível colaboração com outros tribunais) e é usado de forma mínima: só `Agent` + modelo, sem *tools*, memória, *teams* nem AgentOS. As novas tentativas ficam só no Celery (R4). As dependências novas estão justificadas uma a uma (research, tabela final). ADRs em `docs/adr/`. | ✅ |
| Backend Python 3.14 / Django ≥ 5.2.8 / Ninja 1.8.0 / PG 18 / Psycopg 3 | Adotado. | ✅ |
| Celery + Redis só para assincronia real | Só para a IA, os e-mails e as rotinas de reenvio, recuperação e limpeza. | ✅ |
| Object storage Silo + `pgsty/mc` na tag fixada | Serviços `silo` e `mc` no Compose, com `RELEASE.2026-12-16T00-00-00Z`. | ✅ |
| Angular LTS + Tailwind | Angular 21 (LTS; confirmado na implementação, o 22 ainda não é LTS) + Tailwind. | ✅ |
| OIDC com um único provedor ativo (Keycloak 24.0.4, realm TRE-PI), sem cadastro local | `mozilla-django-oidc`, sem senha local. Só o Keycloak é aceito (ADR 0007), e `OIDC_ALLOWED_DOMAINS` é obrigatório. Keycloak 24.0.4 no Compose, para desenvolvimento e testes (R2). | ✅ |
| IA só via LiteLLM interno; modelo configurável | Agno com `LiteLLMOpenAI` (`base_url` = LiteLLM, `id` = `AI_MODEL`), sempre passado explicitamente, para que o modelo padrão da OpenAI do Agno nunca seja usado. `OPENAI_API_KEY` não é definida nos contêineres. Testes verificam a classe do modelo e o `base_url`. Usar provedores fora do LiteLLM exigiria uma emenda à constituição (R4). | ✅ |
| Docker Compose para dev e testes | Todos os serviços em contêineres; os testes rodam via `docker compose run`. | ✅ |
| Deploy OpenShift não detalhado | Só contêineres e variáveis de ambiente. Nada específico do Compose dentro das imagens. | ✅ |
| Idioma | Interface e docs em pt-BR; código em inglês. | ✅ |

**Resultado do gate (pré-pesquisa)**: aprovado, sem violações.

**Reavaliação pós-design (Fase 1)**: aprovado. O data model, os contratos e o quickstart não
introduziram violações, também depois das atualizações de 2026-12-18 e 2026-12-22 (sem rota nova na API, então o contrato e a suíte de anonimato não mudam; sem dependência nova). Há cinco pontos de atenção
para a revisão de código, todos cobertos por testes planejados:

1. O endpoint de download de anexo é o único caminho de entrega, para garantir o nome por
   usuário, a permissão e os cabeçalhos. Nenhuma URL pré-assinada pode ser exposta ao
   navegador.
2. Um usuário com os perfis Laboratório e Gestão prioriza a partir de "Em avaliação" com
   `as_role=MANAGEMENT`. O registro grava o papel efetivo (FR-087). Os testes da máquina de
   estados cobrem a combinação.
3. O painel de emergência não passa pelos serviços de domínio. Alterações em votos e perfis são
   as exceções e chamam os serviços, para manter a média, o `RoleGrant` e a regra de ex-membros
   corretos (R11). O acesso ao painel não pode ampliar o que a pessoa vê na API.
4. O e-mail define quem acessa o painel e quem inicia no Laboratório, mas **não** identifica a pessoa
   no login; isso cabe só ao `oidc_sub`. Por isso, o e-mail não pode ser editado no painel, e um
   e-mail já cadastrado com outro `sub` é recusado (R2, R11). Só as ações "Eliminar dados pessoais" e
   "Liberar e-mail" trocam o e-mail, sempre por um valor neutro e com desativação do cadastro (R11, R14).
   A pessoa pode trocar o próprio e-mail no Keycloak (risco aceito, ADR 0009); o login registra a
   troca em `EmailChange`.
5. Nenhuma *claim* além de `sub`, `preferred_username`, `name` e `email` pode ser lida do ID token
   (FR-111). Desativar, liberar o e-mail e eliminar os dados apagam as sessões da pessoa na hora (R2).

## Project Structure

### Documentation (this feature)

```text
specs/001-catalogo-ideias-mvp/
├── plan.md              # Este arquivo
├── research.md          # Fase 0 — decisões R1–R14 (R1 = busca PostgreSQL FTS)
├── data-model.md        # Fase 1 — entidades, máquina de estados, índices
├── quickstart.md        # Fase 1 — ambiente e roteiro de validação
├── contracts/
│   ├── api.md           # API REST /api/v1 + matriz de visibilidade do autor
│   ├── ai-evaluation.md # Integração com o LiteLLM (entrada permitida, schema de saída)
│   └── notifications.md # Catálogo de e-mails e regras de anonimato
├── checklists/
│   ├── requirements.md
│   └── security.md      # anonimato, segurança e LGPD (avaliado por quem revisa)
└── tasks.md             # Fase 2 (/speckit-tasks — não criado aqui)
```

### Source Code (repository root)

```text
compose.yaml                 # backend, worker, worker-ai, beat, frontend, db, redis, silo, mc,
                             # keycloak, mailpit, ai-stub; perfil "test": frontend-test, e2e
.env.example
README.md
docs/adr/                    # 0001-busca-postgresql-fts.md, 0002-sessao-oidc-backend.md, 000N-agno-litellm.md, ...
docs/incidentes.md           # procedimento de incidente (FR-106)
infra/
├── keycloak/                # realm TRE-PI de desenvolvimento (import), imitando o de produção (R2)
├── nginx/                   # conf do contêiner frontend (SPA + proxy /api, /oidc, /admin)
└── ai-stub/                 # servidor falso OpenAI-compatível (dev/testes)

backend/
├── pyproject.toml           # uv
├── uv.lock
├── Dockerfile
├── manage.py
├── config/                  # settings (django-environ), urls, celery.py, wsgi.py,
│                            # admin_site.py (painel de emergência: acesso e login OIDC)
├── apps/
│   ├── accounts/            # User, RoleGrant, AccessRefusal, EmailChange, oidc.py (regras do Keycloak), views.py (login e saída),
│   │                        # retention.py (recusas), bootstrap do Laboratório, API de perfis
│   ├── ideas/               # Idea, StatusChange, lifecycle.py (máquina de estados),
│   │                        # search.py (FTS pt_unaccent), policies.py (can_see_author), API
│   ├── attachments/         # Attachment, validação por conteúdo, limpeza, storage, download
│   ├── ai_evaluation/       # AIEvaluation, payload.py, prompts.py, client.py (único uso do Agno), tasks.py
│   ├── community/           # Vote, Comment, policies.py (vote_block_reason), serviços e API
│   ├── curation/            # ModerationAction, ocultar/restaurar, API de transições
│   ├── dashboard/           # consultas do painel e API
│   └── notifications/       # Notification (outbox), templates de e-mail, tasks.py (envio e limpeza)
├── templates/emails/
└── tests/
    ├── unit/
    ├── integration/         # inclui test_search_fts.py (acentos, stemming, prefixo, stopwords)
    ├── contract/            # OpenAPI × contracts/api.md; payload da IA
    ├── anonymity/           # SC-006: todas as rotas e e-mails; 403 em /admin/
    └── performance/         # SC-009 com 5.000 ideias (seed_ideas)

frontend/
├── package.json
├── Dockerfile               # build → nginx
├── angular.json
├── src/app/
│   ├── core/                # auth (sessão/me), http (CSRF, erros), guards por perfil
│   ├── shared/              # star-rating, confirm-dialog, file-upload, ai-disclaimer, privacy-notice
│   └── features/
│       ├── catalog/         # /ideias: lista, busca, ordenação, filtro
│       ├── idea/            # página da ideia, votos, comentários
│       ├── idea-editor/     # cadastro/edição de rascunho, anexos, avaliação da IA
│       ├── my-ideas/
│       ├── home/            # página inicial pública em / (FR-009)
│       ├── access/          # telas públicas /acesso-recusado e /sair (FR-001, FR-009)
│       ├── privacy/         # página de privacidade (FR-100)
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
