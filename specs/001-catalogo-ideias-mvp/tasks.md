---
description: "Tarefas de implementação do MVP do Catálogo de Ideias de Inovação do TRE-PI"
---

# Tasks: Catálogo de Ideias de Inovação do TRE-PI — MVP

**Input**: documentos de `specs/001-catalogo-ideias-mvp/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: obrigatórios. O Princípio I da constituição exige TDD: cada tarefa de teste vem antes da implementação correspondente e DEVE falhar antes de o código ser escrito.

**Organization**: as tarefas estão agrupadas por história de usuário, na ordem de prioridade da spec.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode ser feita em paralelo (arquivos diferentes, sem depender de tarefa incompleta do mesmo grupo).
- **Ordem**: vale a posição no documento, não o número. T152 a T164 foram acrescentadas depois, com o login configurável, e ficam na fase a que pertencem, sem renumerar as demais.
- **[Story]**: história a que a tarefa pertence (US1 a US6). Setup, Foundational e as fases finais não têm rótulo.
- **Restrições de campos**: `data-model.md` é a fonte canônica. A lista "Campos (data-model.md)" de uma tarefa cita a definição de cada `Entity.field`, que DEVE ser consultada lá e não é repetida aqui.

## Path Conventions

- Backend: `backend/` (Django, um app por domínio em `backend/apps/`, testes em `backend/tests/`).
- Frontend: `frontend/src/app/` (testes Vitest ao lado do código, `*.spec.ts`) e `frontend/e2e/` (Playwright).
- Em cada app Django: `models.py`, `services.py`, `schemas.py`, `api.py`, salvo indicação na tarefa.
- Testes e comandos rodam sempre pelo Docker Compose (ver quickstart, "Rodar os testes").
- Interface e documentação em pt-BR; nomes e comentários de código em inglês.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: projetos, contêineres e ferramentas

- [X] T001 Criar o projeto backend em `backend/` com `uv`: `backend/pyproject.toml`, `backend/uv.lock`, `backend/manage.py`, `backend/config/` e os apps vazios `accounts`, `ideas`, `attachments`, `ai_evaluation`, `community`, `curation`, `dashboard` e `notifications` em `backend/apps/`, com as dependências do plan.md ("Primary Dependencies") e as de teste (pytest, pytest-django, factory_boy)
- [X] T002 [P] Criar o projeto Angular em `frontend/` (confirmar antes que a versão 22 é a LTS, research R9), com componentes standalone, Tailwind CSS e Vitest: `frontend/package.json`, `frontend/angular.json`, `frontend/src/app/`
- [X] T003 Configurar lint, formatação e pytest (diretórios `unit`, `integration`, `contract`, `anonymity` e `performance`) em `backend/pyproject.toml` e `backend/tests/`
- [X] T004 Configurar lint e formatação em `frontend/package.json` e Playwright com `@axe-core/playwright` e tag `@a11y` em `frontend/e2e/playwright.config.ts`
- [X] T005 [P] Criar `backend/Dockerfile`, usado por backend, worker e beat, com libmagic, `AGNO_TELEMETRY=false` e sem `OPENAI_API_KEY`
- [X] T006 [P] Criar `frontend/Dockerfile` (build → nginx) e `infra/nginx/default.conf`: SPA com fallback, proxy de `/api`, `/oidc` e `/admin` na mesma origem, limite de corpo compatível com vídeos de 200 MB e log de acesso sem a *query string* (research R9, R14)
- [X] T007 [P] Criar o realm de desenvolvimento `TRE-PI` para Keycloak 24.0.4 em `infra/keycloak/tre-pi-realm.json`, com cliente OIDC *confidential*, os usuários `lab1`, `gestor1`, `servidor1`, `servidor2` e `ti1` com e-mail `<usuário>@tre-pi.example`, e `externo1` com e-mail de outro domínio (quickstart, "Subir o ambiente")
- [X] T008 [P] Criar o servidor falso compatível com a OpenAI em `infra/ai-stub/`: `POST /chat/completions` determinístico, marcadores `[ai:fail]`, `[ai:unavailable]`, `[ai:invalid]` e `[ai:slow]`, os dois modos de `response_format` e `GET /_last_request` (contracts/ai-evaluation.md, "Stub")
- [X] T009 Criar `compose.yaml` com backend, worker (fila padrão), worker-ai (fila `ai`), beat, frontend, db (postgres:18), redis, silo e mc (imagens `pgsty/*` na tag da constituição, com criação do bucket privado), keycloak, mailpit e ai-stub, mais `frontend-test` e `e2e` no perfil `test`; e `.env.example` com todas as variáveis citadas em research.md e contracts/, incluindo `OIDC_PROVIDER=keycloak` e `OIDC_ALLOWED_DOMAINS=tre-pi.example` (depende de T005, T006, T007, T008)

**Checkpoint**: `docker compose up -d --build` sobe todos os serviços.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: login, modelos centrais, política de anonimato, outbox de e-mail e casca da SPA

**⚠️ CRITICAL**: nenhuma história começa antes do fim desta fase.

### Tests for Foundational

- [X] T010 [P] Testes da configuração em `backend/tests/unit/test_settings.py`: `AI_ENABLED` desligada por padrão; `AI_PROVIDER_NOTICE` obrigatória com a IA ligada; `PRIVACY_CONTACT` obrigatória fora do desenvolvimento; `EMERGENCY_ADMIN_USERS` vazia por padrão; a aplicação não inicia com `OIDC_PROVIDER` ausente ou inválido, `OIDC_ALLOWED_DOMAINS` vazio (nos dois provedores) ou credencial ou endereço faltando, e o erro diz qual variável falta; endereços do Google fixos, sem efeito de `OIDC_OP_*`; `ACCESS_REFUSAL_RETENTION_DAYS` com padrão 90; `AI_STALE_MINUTES` maior que `AI_TIMEOUT_SECONDS` e que o *backoff* máximo; `AI_MAX_TIMEOUT_CYCLES` com padrão 3; tarefas da IA roteadas à fila `ai` e as demais, à padrão (FR-001, FR-105, FR-107, FR-108, SC-005, research R2, R3, R11, R14)
- [X] T011 [P] Testes de login em `backend/tests/integration/test_oidc_login.py`: criação só com as claims permitidas, atualização de login, nome e e-mail a cada entrada, uso da parte do e-mail antes do `@` quando `name` não vem, ausência de `last_login` e de senha utilizável, recusa de usuário inativo, e membros iniciais do Laboratório, citados por e-mail sem diferenciar maiúsculas, aplicados só na criação, com `RoleGrant` sem ator (FR-001, FR-002, FR-006)
- [X] T152 [P] Testes das regras dos dois provedores em `backend/tests/integration/test_oidc_providers.py`, com ID tokens assinados por chave de teste e HTTP simulado: no Google, `hd` ausente ou fora da lista, domínio do e-mail fora da lista, subdomínio e `email_verified=false` são recusados; no Keycloak, vale o domínio do e-mail, sem exigir `email_verified`; `iss`, `aud` e assinatura inválidos são recusados; `username` vem de `preferred_username` ou do e-mail; a recusa por domínio, inclusive sem `hd` ou com e-mail de fora não verificado, grava só um `AccessRefusal`, sem `User` nem sessão; provedor fora do ar ou com tempo esgotado no *callback* leva a `falha`, sem sessão; os demais motivos não gravam nada (FR-001, FR-107, FR-108, FR-109, research R2)
- [X] T153 [P] Testes de identidade em `backend/tests/integration/test_oidc_identity.py`: a pessoa é reconhecida só por `oidc_sub`; e-mail já cadastrado com outro `sub` é recusado sem criar nem alterar usuário, também quando difere só em maiúsculas, quando o e-mail de um usuário existente muda para o de outro e em dois primeiros acessos simultâneos (FR-108)
- [X] T012 [P] Testes de sessão em `backend/tests/integration/test_session.py`: expiração fixa de `SESSION_MAX_HOURS` que o uso não prolonga, sessão aberta que continua valendo com o provedor fora do ar, `401` após desativar o usuário, perfis relidos a cada pedido, CSRF nas escritas, saída por `POST /oidc/logout/` que encerra só a sessão do catálogo, sem chamar o provedor, e leva a `/saida` (`GET` responde `405`), *callback* que leva a `/acesso-recusado` com cada `motivo` e sem o e-mail no endereço, `?trocar_conta=1` com o `prompt` de cada provedor, e formato `{code, message}` dos erros (FR-001, FR-008, FR-009, FR-109, contracts/api.md, "Login e saída")
- [X] T013 [P] Testes de `Idea` e `StatusChange` em `backend/tests/integration/test_idea_models.py`: `CHECK`s, regras derivadas, `StatusChange` imutável depois de criado, salvo `justification`, migração de `pt_unaccent` e atualização automática de `search_vector` (data-model.md, "Idea", "StatusChange" e "Configuração de busca")
- [X] T014 [P] Testes da política de anonimato em `backend/tests/unit/test_author_policy.py`, cobrindo todas as células da matriz de contracts/api.md, Laboratório e Gestão ao mesmo tempo, nome original do anexo e acesso ao painel de emergência sem efeito sobre a política (FR-060)
- [X] T015 [P] Testes do motor de transições em `backend/tests/unit/test_lifecycle_engine.py`: publicação pelo autor, recusa de transição fora da tabela ou de papel errado, recusa com ideia oculta, revelação ao sair de `IN_REVIEW` que nunca volta atrás e gravação de `StatusChange` com `actor_is_author` (research R6)
- [X] T016 [P] Testes do outbox em `backend/tests/integration/test_notification_outbox.py`: gravação na transação do evento, envio só após o commit, SMTP ou Redis fora do ar sem falhar a ação, reenvio até `EMAIL_MAX_ATTEMPTS`, remetente fixo, link absoluto e nenhum e-mail criado para usuário desativado (FR-090, FR-091)
- [X] T017 [P] Testes de logs em `backend/tests/integration/test_log_privacy.py`: nome, e-mail, título, descrição, comentário e nome original de anexo ausentes dos logs do Django e do Celery, inclusive em exceções, erros de SQL e mensagens de login recusado ou com falha da `mozilla-django-oidc` (FR-104, research R2)
- [X] T018 [P] Testes de contrato de `GET /config` (público, com `access_refusal_retention_days` e `login_provider`) e `GET /me` em `backend/tests/contract/test_session_api.py`
- [X] T019 [P] Testes Vitest da casca em `frontend/src/app/core/core.spec.ts`: guards por perfil, envio do CSRF, e `401` durante a escrita mantendo o texto em memória, com aviso, orientação sobre a conta institucional aberta e login em outra aba (FR-009)
- [X] T020 [P] Teste E2E `@a11y` em `frontend/e2e/privacy.spec.ts`: rodapé leva a `/privacidade`, acessível sem login, com todos os itens de FR-100, inclusive o serviço de login conforme `login_provider` (com o Google, a participação de um terceiro), o registro das recusas de acesso e os dois prazos, o canal de FR-102 e "pular para o conteúdo"
- [X] T154 [P] Testes Vitest das telas de acesso em `frontend/src/app/features/access/access.spec.ts`: texto de cada `motivo` e de um motivo desconhecido; em `dominio`, aviso de que a tentativa foi registrada, link para `/privacidade` e "Entrar com outra conta"; em `cadastro` e `desativado`, orientação para procurar a TI; em `falha`, orientação para tentar de novo ou procurar a TI, sem detalhes técnicos; em `/saida`, o aviso conforme `login_provider`; nenhuma das telas inicia o login sozinha (FR-001, FR-009, FR-107, FR-108, FR-109)
- [X] T155 [P] Teste E2E `@a11y` em `frontend/e2e/access.spec.ts`: `externo1` é recusado e depois entra como `servidor1` por "Entrar com outra conta"; "Sair" leva a `/saida`, e "Entrar" volta sem pedir senha (quickstart §11, passos 1 e 4)

### Implementation for Foundational

- [X] T021 Implementar a configuração por ambiente em `backend/config/settings.py` (django-environ, PostgreSQL, S3, e-mail, cookies seguros, limites de upload, provedor OIDC) com as validações de T010
- [X] T022 Implementar o filtro de logs de Django e Celery em `backend/config/logging.py` (FR-104, research R14)
- [X] T023 [P] Configurar Celery, beat e as filas `ai` e padrão em `backend/config/celery.py` (research R3)
- [X] T024 [P] Criar `User` e `RoleGrant` e a migração em `backend/apps/accounts/models.py`. Campos (data-model.md): `User.id`, `User.oidc_sub`, `User.username`, `User.full_name`, `User.email`, `User.is_lab`, `User.is_management`, `User.is_active`, `User.date_joined`, `RoleGrant.id`, `RoleGrant.subject`, `RoleGrant.role`, `RoleGrant.action`, `RoleGrant.actor`, `RoleGrant.created_at` (FR-003)
- [X] T156 Criar `AccessRefusal` e a migração em `backend/apps/accounts/models.py`. Campos (data-model.md): `AccessRefusal.id`, `AccessRefusal.email`, `AccessRefusal.created_at` (FR-107; depende de T024)
- [X] T025 Implementar o cálculo de acesso ao painel de emergência, pelo e-mail, em `backend/apps/accounts/policies.py`, usado também por `is_staff`, `has_perm` e `has_module_perms` em `backend/apps/accounts/models.py` (research R11; depende de T024)
- [X] T026 Implementar o backend OIDC em `backend/apps/accounts/oidc.py`: regras de cada provedor, claims lidas do ID token validado, reconhecimento só por `oidc_sub`, recusa de e-mail já cadastrado, gravação de `AccessRefusal`, expiração fixa da sessão e bootstrap do Laboratório por e-mail (research R2; depende de T021, T156)
- [X] T157 Implementar as rotas `/oidc/*` em `backend/apps/accounts/views.py` e `backend/config/urls.py`: entrada com `?trocar_conta=1`, *callback* com o motivo da recusa e saída só do catálogo (contracts/api.md, "Login e saída"; depende de T026)
- [X] T027 Criar `Idea`, `IdeaStatus` e `StatusChange` em `backend/apps/ideas/models.py`, com a migração de `unaccent` e `pt_unaccent` antes da coluna gerada, índices e constraints; usar o plano B de research R1 se `GeneratedField` recusar a expressão. Campos (data-model.md): `Idea.id`, `Idea.author`, `Idea.title`, `Idea.description`, `Idea.status`, `Idea.content_version`, `Idea.published_at`, `Idea.author_revealed`, `Idea.revealed_at`, `Idea.is_hidden`, `Idea.vote_count`, `Idea.vote_sum`, `Idea.search_vector`, `Idea.created_at`, `Idea.updated_at`, `StatusChange.id`, `StatusChange.idea`, `StatusChange.from_status`, `StatusChange.to_status`, `StatusChange.actor`, `StatusChange.actor_role`, `StatusChange.actor_is_author`, `StatusChange.is_revert`, `StatusChange.reverts`, `StatusChange.justification`, `StatusChange.created_at` (depende de T024)
- [X] T028 Criar as factories de `User`, `RoleGrant`, `AccessRefusal`, `Idea` e `StatusChange` em `backend/tests/factories.py` e as fixtures de sessão por perfil em `backend/tests/conftest.py` (depende de T027)
- [X] T029 Implementar `can_see_author`, `can_see_original_filename`, `can_see_ai_evaluation` e a visibilidade da ideia (rascunho, oculta, publicada) em `backend/apps/ideas/policies.py` (research R7; depende de T027)
- [X] T030 Implementar o motor `transition(idea, to, actor, role)` em `backend/apps/ideas/lifecycle.py`, com `select_for_update`, revelação e registro, e a tabela só com a transição de `AUTHOR` (research R6; depende de T027)
- [X] T031 Criar `Notification` em `backend/apps/notifications/models.py` e o serviço que renderiza e grava o e-mail com contexto filtrado pela política, sem criar e-mail para usuário desativado, em `backend/apps/notifications/services.py`. Campos (data-model.md): `Notification.id`, `Notification.recipient`, `Notification.reason`, `Notification.idea`, `Notification.subject`, `Notification.body_text`, `Notification.status`, `Notification.attempts`, `Notification.last_error`, `Notification.created_at`, `Notification.sent_at` (depende de T029)
- [X] T032 Implementar o envio com *retry* exponencial e o *job* de reenvio a cada minuto em `backend/apps/notifications/tasks.py` (contracts/notifications.md, "Garantias de entrega"; depende de T031, T023)
- [X] T033 Criar a instância Ninja com autenticação por sessão, CSRF, paginação, erros padronizados, `GET /config` e `GET /me` em `backend/config/api.py` e `backend/apps/accounts/api.py` (contracts/api.md, "Convenções"; depende de T157)
- [X] T034 Implementar sessão, entrada e saída, cliente HTTP, tratamento de `401` e guards por perfil em `frontend/src/app/core/`
- [X] T035 Implementar o layout acessível (menu por perfil, "Sair", "pular para o conteúdo", foco visível, rodapé com link de privacidade, região `aria-live`) e as rotas em `frontend/src/app/app.ts` e `frontend/src/app/app.routes.ts` (depende de T034)
- [X] T158 Implementar as telas públicas `/acesso-recusado` e `/saida` em `frontend/src/app/features/access/`, com textos conforme `motivo` e `login_provider` (research R2; depende de T035)
- [X] T036 Implementar a página `/privacidade` em `frontend/src/app/features/privacy/`, com prazos, serviço de login conforme `login_provider`, aviso sobre o registro das recusas de acesso, canal do encarregado e texto do provedor vindos de `GET /config` (FR-100, FR-102, FR-107; depende de T035)
- [X] T037 [P] Criar os auxiliares E2E de login pelo Keycloak e de preparação de dados pela API em `frontend/e2e/support/`

**Checkpoint**: uma pessoa entra pelo Keycloak local e sai, uma conta de fora é recusada, e quem entrou vê a casca da aplicação e a página de privacidade; os testes da fase passam.

---

## Phase 3: User Story 1 - Cadastrar uma ideia e receber orientação da IA (Priority: P1) 🎯 MVP

**Goal**: o servidor cadastra um rascunho com anexos, pede a avaliação da IA se quiser, edita e publica.

**Independent Test**: cenário 1 do quickstart. Cadastrar com anexo, receber o e-mail, ver notas e sugestões, editar, pedir nova avaliação e publicar; a ideia aparece como "Em avaliação" numa listagem simples, sem o autor.

### Tests for User Story 1 ⚠️

- [X] T038 [P] [US1] Testes de contrato de `POST/GET/PATCH/DELETE /ideas`, `GET /ideas`, `GET /ideas/mine` e `POST /ideas/{id}/publish` em `backend/tests/contract/test_ideas_api.py`, incluindo `404` para rascunho alheio, `409 not_editable` e `evaluation_cancelled` verdadeiro só quando a edição cancela um pedido
- [X] T039 [P] [US1] Testes dos serviços de rascunho em `backend/tests/integration/test_idea_drafts.py`: `content_version`, publicação com a IA pendente, falha ou desligada, exclusão de rascunho que já gerou e-mail, e nenhuma ordenação influenciada pela IA (FR-011, FR-019 a FR-024, SC-003)
- [X] T040 [P] [US1] Testes do tipo pelo conteúdo em `backend/tests/unit/test_file_detection.py`: aceitos de FR-012 e recusa de HTML, SVG, executável e arquivos disfarçados (SC-008)
- [X] T041 [P] [US1] Testes da remoção de metadados em `backend/tests/unit/test_metadata_stripping.py`, com arquivos gerados em `backend/tests/fixtures/files.py` que tenham metadados em todos os locais de FR-028: PDF com senha, corrompido, só com restrições de uso, assinado e imagens com EXIF e GPS (SC-013, research R5, R13)
- [X] T042 [P] [US1] Testes de contrato do envio e da exclusão de anexos em `backend/tests/contract/test_attachments_api.py`: limites, `415`, `413`, `409`, `422`, `warnings`, `evaluation_cancelled` no envio e na exclusão, e nada gravado em caso de recusa (FR-013)
- [X] T043 [P] [US1] Testes do download em `backend/tests/integration/test_attachment_download.py`: cabeçalhos exatos, `Range`, nome conforme quem pede e `404` por visibilidade (rascunho, oculta) para todos os formatos (FR-014, FR-029, SC-014)
- [X] T044 [P] [US1] Testes da limpeza do storage em `backend/tests/integration/test_storage_cleanup.py`: remoção após o commit, também em cascata, e *job* que apaga objetos sem registro com mais de 1 hora (FR-021)
- [X] T045 [P] [US1] Teste de contrato em `backend/tests/contract/test_ai_payload.py`, contra `GET /_last_request` do ai-stub: nenhum item da lista "Proibido" de contracts/ai-evaluation.md é enviado (SC-007)
- [X] T046 [P] [US1] Testes do agente montado em `backend/tests/unit/test_ai_client.py`: classe `OpenAILike` (reserva de research R4), `base_url`, `retries=0` no modelo e no agente, `max_retries=0`, telemetria, memória, sessões e conhecimento desligados, e escolha do modo de saída (research R4)
- [X] T047 [P] [US1] Testes do fluxo da IA contra o ai-stub, com Agno real, em `backend/tests/integration/test_ai_evaluation.py`: cada linha da tabela "Tratamento de falhas", inclusive IA fora do ar além de `AI_MAX_ATTEMPTS` sem virar `FAILED`; tempo excedido em 3 ciclos virando `FAILED` só com outra ideia concluída no período, com `timeout_cycles` zerado por falha de outro tipo; `attempts` zerado a cada ciclo; entrada repetida na fila sem efeito; `RUNNING` interrompida retomada sem gravar resultado atrasado; pedido cancelado por edição de texto ou anexo antes do início, sem nada enviado; uma avaliação em andamento por ideia, `outdated`, anexos não considerados, conclusão após a publicação, rascunho excluído durante a avaliação, e e-mail ao autor (FR-015 a FR-020, FR-027, FR-105)
- [X] T048 [P] [US1] Testes de contrato de `GET/POST /ideas/{id}/ai-evaluation` em `backend/tests/contract/test_ai_evaluation_api.py`: `202`, `200` com a existente, `204`, `404` para Gestão e demais servidores, estado `FAILED` visível ao autor, nova tentativa após a publicação só com `FAILED` (senão `409 evaluation_not_allowed`), e salvar a ideia sem nenhum envio
- [X] T049 [P] [US1] Criar a base da suíte de anonimato (autor com dados únicos e busca na resposta serializada) em `backend/tests/anonymity/conftest.py` e os testes de listagem, detalhe, anexos e avaliação da IA em `backend/tests/anonymity/test_ideas.py` (FR-060, SC-006)
- [X] T050 [P] [US1] Testes Vitest do editor em `frontend/src/app/features/idea-editor/idea-editor.spec.ts`: caixa da IA marcada por padrão, ordem salvar → anexar → pedir avaliação, rascunho preservado se um passo falhar, avisos fixos, aviso de vídeo e aviso de pedido cancelado quando a API devolve `evaluation_cancelled` e nenhum novo pedido é feito
- [X] T051 [P] [US1] Testes Vitest de `file-upload`, `ai-disclaimer` e `privacy-notice` em `frontend/src/app/shared/us1-components.spec.ts`, e de "Minhas ideias" (todos os status, inclusive rascunho e oculta) em `frontend/src/app/features/my-ideas/my-ideas.spec.ts`
- [X] T052 [P] [US1] Teste E2E da jornada, com axe e uso só com teclado, em `frontend/e2e/us1-idea.spec.ts`

### Implementation for User Story 1

- [X] T053 [P] [US1] Criar `Attachment` e a migração em `backend/apps/attachments/models.py`. Campos (data-model.md): `Attachment.id`, `Attachment.idea`, `Attachment.storage_key`, `Attachment.original_name`, `Attachment.display_name`, `Attachment.mime_type`, `Attachment.kind`, `Attachment.size_bytes`, `Attachment.metadata_stripped`
- [X] T054 [P] [US1] Criar `AIEvaluation`, o índice único parcial e a migração em `backend/apps/ai_evaluation/models.py`. Campos (data-model.md): `AIEvaluation.id`, `AIEvaluation.idea`, `AIEvaluation.status`, `AIEvaluation.evaluated_version`, `AIEvaluation.cost_score`, `AIEvaluation.feasibility_score`, `AIEvaluation.execution_score`, `AIEvaluation.suggestions`, `AIEvaluation.skipped_attachments`, `AIEvaluation.model_name`, `AIEvaluation.failure_reason`, `AIEvaluation.attempts`, `AIEvaluation.timeout_cycles`, `AIEvaluation.queued_at`, `AIEvaluation.requested_at`, `AIEvaluation.started_at`, `AIEvaluation.completed_at`
- [X] T055 [P] [US1] Implementar criar, editar, excluir e publicar rascunho em `backend/apps/ideas/services.py`, com validação de data-model.md `Idea.title` e data-model.md `Idea.description`
- [X] T056 [P] [US1] Implementar a detecção de tipo com a lista permitida de research R5 em `backend/apps/attachments/detection.py`
- [X] T057 [P] [US1] Implementar a limpeza e a conferência de PDF e imagem em `backend/apps/attachments/stripping.py` (research R5, R13)
- [X] T058 [US1] Implementar envio (tipo → limites → limpeza → conferência → gravação) e exclusão com incremento de `content_version` em `backend/apps/attachments/services.py` (depende de T053, T056, T057)
- [X] T059 [US1] Implementar a remoção do objeto após o commit em `backend/apps/attachments/signals.py` e o *job* diário de órfãos em `backend/apps/attachments/tasks.py` (depende de T053)
- [X] T060 [US1] Implementar os schemas com *resolvers* da política em `backend/apps/ideas/schemas.py` e as rotas de ideia em `backend/apps/ideas/api.py`, com `GET /ideas` só paginado, por data e sem ocultas (busca e filtros ficam na US4) (depende de T055, T053)
- [X] T061 [US1] Implementar envio, exclusão e download em *streaming* em `backend/apps/attachments/api.py`, sem expor URL pré-assinada (depende de T058, T060)
- [X] T062 [P] [US1] Implementar `build_ai_payload` em `backend/apps/ai_evaluation/payload.py` e o prompt versionado em `backend/apps/ai_evaluation/prompts.py` (contracts/ai-evaluation.md; depende de T053)
- [X] T063 [P] [US1] Implementar `AIEvaluationResult` e o cliente Agno, único módulo que importa o Agno, em `backend/apps/ai_evaluation/client.py` (research R4)
- [X] T064 [US1] Implementar o pedido de avaliação em `backend/apps/ai_evaluation/services.py` e, em `backend/apps/ai_evaluation/tasks.py`, a tarefa com *backoff*, a conferência de `AI_ENABLED` logo antes da chamada e o *job* que retoma avaliações `PENDING` e `RUNNING` paradas, com as regras de ciclo e de tempo excedido; chamar o cancelamento do pedido não iniciado nas edições de `backend/apps/ideas/services.py` e `backend/apps/attachments/services.py` e devolver `evaluation_cancelled` nas rotas de `backend/apps/ideas/api.py` e `backend/apps/attachments/api.py` (data-model.md, "AIEvaluation"; depende de T054, T060, T061, T062, T063)
- [X] T065 [US1] Adicionar o e-mail `AI_EVALUATION_READY` em `backend/templates/emails/ai_evaluation_ready.txt` e emiti-lo na conclusão em `backend/apps/ai_evaluation/services.py` (FR-018; depende de T064)
- [X] T066 [US1] Implementar as rotas em `backend/apps/ai_evaluation/api.py`, devolvendo a avaliação mais recente em qualquer estado, inclusive `FAILED` (FR-027), com o aviso de FR-026 (depende de T064)
- [X] T067 [P] [US1] Implementar `file-upload`, `ai-disclaimer` e `privacy-notice` em `frontend/src/app/shared/`, ligados aos campos por `aria-describedby`
- [X] T068 [US1] Implementar o cadastro e a edição em `frontend/src/app/features/idea-editor/`, com limites de `GET /config`, avisos de FR-010, FR-028 e FR-101 e a caixa de envio à IA e o aviso de pedido cancelado (depende de T067)
- [X] T069 [US1] Implementar a página da ideia em `frontend/src/app/features/idea/`: conteúdo, anexos, avaliação da IA com situação e "versão anterior", botão de envio à IA com o aviso do provedor externo, nova tentativa também após publicar quando a avaliação falhou, aviso se o pedido acompanhado na página for cancelado, publicar e excluir rascunho (FR-054; depende de T067)
- [X] T070 [P] [US1] Implementar "Minhas ideias" em `frontend/src/app/features/my-ideas/` (FR-062)
- [X] T071 [P] [US1] Implementar a listagem simples em `frontend/src/app/features/catalog/`

**Checkpoint**: a US1 funciona sozinha, com a IA ligada, com falha ou desligada.

---

## Phase 4: User Story 2 - Avaliar ideias da comunidade (Priority: P2)

**Goal**: voto de 1 a 5 estrelas em um clique, com média, contagem e nomes visíveis.

**Independent Test**: cenário 2 do quickstart, com uma ideia publicada criada por outro usuário.

### Tests for User Story 2 ⚠️

- [X] T072 [P] [US2] Testes de `vote_block_reason` em `backend/tests/unit/test_vote_policy.py`: ordem dos motivos de research R12, membro e ex-membro do Laboratório, saída mais recente, votação reaberta e TI do painel (FR-031, FR-036, FR-037)
- [X] T073 [P] [US2] Testes do serviço de voto em `backend/tests/integration/test_vote_service.py`: troca sem contar duas vezes, votos concorrentes, votação encerrada e conferência de `vote_sum` e `vote_count` contra `Vote` (FR-030, FR-032 a FR-034, research R8)
- [X] T074 [P] [US2] Testes de contrato de `PUT /ideas/{id}/vote` e `GET /ideas/{id}/voters` em `backend/tests/contract/test_votes_api.py`, com cada código de erro e sem estrelas na lista de nomes (FR-035)
- [X] T075 [P] [US2] Testes de anonimato de voto e avaliadores em `backend/tests/anonymity/test_votes.py`, inclusive `vote_block_reason="AUTHOR"` só para o autor
- [X] T076 [P] [US2] Testes Vitest das estrelas em `frontend/src/app/shared/star-rating/star-rating.spec.ts`: `radiogroup` nativo, envio com um clique ou pelo teclado, `aria-live` e voto recusado atualizando a tela
- [X] T077 [P] [US2] Teste E2E com axe, só com teclado e resultado em até 1 s, em `frontend/e2e/us2-vote.spec.ts` (SC-002)

### Implementation for User Story 2

- [X] T078 [US2] Criar `Vote`, a migração em `backend/apps/community/models.py` e a factory em `backend/tests/factories.py`. Campos (data-model.md): `Vote.id`, `Vote.idea`, `Vote.voter`, `Vote.stars`, `Vote.updated_at`
- [X] T079 [US2] Implementar `vote_block_reason` em `backend/apps/community/policies.py` (depende de T078)
- [X] T080 [US2] Implementar o voto transacional e o recálculo de totais de uma ideia em `backend/apps/community/services.py` (depende de T079)
- [X] T081 [US2] Implementar as rotas de voto e avaliadores em `backend/apps/community/api.py` e preencher `my_vote`, `can_vote` e `vote_block_reason` em `backend/apps/ideas/schemas.py` (depende de T080)
- [X] T082 [P] [US2] Implementar o componente de estrelas em `frontend/src/app/shared/star-rating/`
- [X] T083 [US2] Integrar a votação em `frontend/src/app/features/idea/vote-panel/` e na página da ideia: média ou "sem avaliações", contagem, nomes, motivo do bloqueio e aviso de FR-101 (FR-054; depende de T082, T081)

**Checkpoint**: US1 e US2 funcionam.

---

## Phase 5: User Story 3 - Discutir a ideia em comentários (Priority: P3)

**Goal**: comentários e respostas identificados pelo nome, com e-mails e sem marcar a autoria da ideia.

**Independent Test**: cenário 3 do quickstart.

### Tests for User Story 3 ⚠️

- [X] T084 [P] [US3] Testes do serviço em `backend/tests/integration/test_comment_service.py`: discussão aberta por status, ideia oculta, resposta só na mesma ideia, e e-mails sem notificar a própria ação nem duplicar `NEW_COMMENT` e `NEW_REPLY` (FR-040 a FR-045)
- [X] T085 [P] [US3] Testes de contrato de `GET/POST /ideas/{id}/comments` em `backend/tests/contract/test_comments_api.py`: árvore, ordem, comentário oculto e `409 discussion_closed`
- [X] T086 [P] [US3] Testes de anonimato em `backend/tests/anonymity/test_comments.py` nos dois cenários de research R7 (autor não comenta; autor comenta), incluindo assunto, corpo, remetente e cabeçalhos dos e-mails
- [X] T087 [P] [US3] Testes Vitest em `frontend/src/app/features/idea/comments/comments.spec.ts`: aninhamento, discussão encerrada, texto mantido após recusa e lembrete de FR-063 só para o Laboratório em ideia não revelada
- [X] T088 [P] [US3] Teste E2E com axe e Mailpit em `frontend/e2e/us3-comments.spec.ts`

### Implementation for User Story 3

- [X] T089 [US3] Criar `Comment`, a migração em `backend/apps/community/models.py` e a factory em `backend/tests/factories.py`. Campos (data-model.md): `Comment.id`, `Comment.idea`, `Comment.author`, `Comment.parent`, `Comment.text`, `Comment.is_hidden`, `Comment.created_at`
- [X] T090 [P] [US3] Criar os e-mails `NEW_COMMENT` e `NEW_REPLY` em `backend/templates/emails/new_comment.txt` e `backend/templates/emails/new_reply.txt` (contracts/notifications.md)
- [X] T091 [US3] Implementar a criação de comentários e as notificações em `backend/apps/community/services.py` (depende de T089, T090)
- [X] T092 [US3] Implementar `CommentOut` em `backend/apps/community/schemas.py` e as rotas em `backend/apps/community/api.py`, sem indicador de autoria (depende de T091)
- [X] T093 [US3] Implementar a discussão em `frontend/src/app/features/idea/comments/` e incluí-la na página da ideia (depende de T092)

**Checkpoint**: US1 a US3 funcionam.

---

## Phase 6: User Story 4 - Consultar o catálogo (Priority: P4)

**Goal**: busca textual, ordenação e filtro por status.

**Independent Test**: cenário 4 do quickstart, com ideias em vários status criadas por factories.

### Tests for User Story 4 ⚠️

- [X] T094 [P] [US4] Testes da busca em `backend/tests/integration/test_search_fts.py`: acentos, maiúsculas, stemming, prefixo, AND, só stopwords, caracteres especiais do `tsquery` e entrada sempre como parâmetro (research R1)
- [X] T095 [P] [US4] Testes de contrato de `q`, `status`, `sort` e `include_hidden` em `backend/tests/contract/test_catalog_api.py`: empates, ideias sem votos por último, rascunhos e ocultas ausentes, `include_hidden` só para o Laboratório (FR-050 a FR-053)
- [X] T096 [P] [US4] Testes de anonimato da busca em `backend/tests/anonymity/test_search.py`: buscar nome, login ou e-mail do autor não encontra a ideia
- [X] T097 [P] [US4] Teste de desempenho em `backend/tests/performance/test_catalog.py`, com 5.000 ideias, meta de 300 ms no backend e `EXPLAIN` confirmando o índice GIN (SC-009), e teste do comando `seed_ideas` em `backend/tests/integration/test_seed_ideas.py`
- [X] T098 [P] [US4] Testes Vitest em `frontend/src/app/features/catalog/catalog.spec.ts`: parâmetros na URL, nenhum resultado e "sem avaliações"
- [X] T099 [P] [US4] Teste E2E com axe e só com teclado em `frontend/e2e/us4-catalog.spec.ts`

### Implementation for User Story 4

- [X] T100 [US4] Implementar a normalização da consulta e o filtro em `backend/apps/ideas/search.py`, com `fold_plural` em cada palavra (research R1)
- [X] T101 [US4] Acrescentar busca, filtro e ordenação a `GET /ideas` em `backend/apps/ideas/api.py`, com a ordenação `rating` em `backend/apps/ideas/queries.py`, reutilizada pelo painel (research R8; depende de T100)
- [X] T102 [P] [US4] Criar o comando `seed_ideas --count` em `backend/apps/ideas/management/commands/seed_ideas.py`
- [X] T103 [US4] Acrescentar busca, ordenação, filtro e paginação a `frontend/src/app/features/catalog/` (depende de T101)

**Checkpoint**: US1 a US4 funcionam.

---

## Phase 7: User Story 5 - Curadoria pelo Laboratório de Inovação (Priority: P5)

**Goal**: o Laboratório conduz o ciclo de vida, modera conteúdo e administra perfis.

**Independent Test**: cenário 5 do quickstart.

### Tests for User Story 5 ⚠️

- [X] T104 [P] [US5] Testes exaustivos de status × papel Laboratório e da reversão em `backend/tests/unit/test_lifecycle_lab.py`: repetição um status por vez, nunca a Rascunho, reabertura com votos mantidos e autor revelado, justificativa obrigatória e recusa com ideia oculta (FR-070, FR-071, FR-088)
- [X] T105 [P] [US5] Testes de `STATUS_CHANGED` e `CONTENT_HIDDEN` em `backend/tests/integration/test_curation_notifications.py`, sem e-mail sobre a própria ação e sem revelar o autor da ideia a quem teve um comentário ocultado (FR-073, FR-074)
- [X] T106 [P] [US5] Testes de ocultar e restaurar em `backend/tests/integration/test_moderation.py`: justificativa, registro, `actor_is_author`, votos, comentários e respostas preservados (FR-074 a FR-079)
- [X] T107 [P] [US5] Testes do serviço de perfis em `backend/tests/integration/test_roles.py`: registro, efeito no pedido seguinte, auto-remoção, último membro ativo, sem contar desativados, recusa de perfil a desativado, retirada na eliminação de dados sem a proteção do último membro ativo e remoções concorrentes (FR-004, FR-005)
- [X] T108 [P] [US5] Testes de contrato de transições, reversão, histórico e moderação em `backend/tests/contract/test_curation_api.py`
- [X] T109 [P] [US5] Testes de contrato de `GET /users` e `/roles/*` em `backend/tests/contract/test_roles_api.py`: desativados ausentes da busca e indicados por `is_active` na lista de membros, `409 user_inactive` e `409 last_lab_member` (FR-004, FR-005)
- [X] T110 [P] [US5] Testes de anonimato em `backend/tests/anonymity/test_curation.py`: e-mail de ocultação, rotas restritas e autor visível a todos após o encerramento e a reabertura (FR-061)
- [X] T111 [P] [US5] Testes Vitest em `frontend/src/app/features/curation/curation.spec.ts`: confirmação, justificativa obrigatória, lembrete de FR-063 e ações só permitidas (FR-063, FR-072)
- [X] T112 [P] [US5] Testes Vitest em `frontend/src/app/features/roles/roles.spec.ts`, incluindo a informação de que a pessoa precisa ter entrado ao menos uma vez (research R2) e a indicação "desativado" na lista de membros (FR-004)
- [X] T113 [P] [US5] Teste E2E com axe em `frontend/e2e/us5-curation.spec.ts`

### Implementation for User Story 5

- [X] T114 [US5] Acrescentar as transições do Laboratório e `revert` em `backend/apps/ideas/lifecycle.py`
- [X] T115 [US5] Criar `backend/templates/emails/status_changed.txt` e emitir `STATUS_CHANGED` em `backend/apps/ideas/lifecycle.py` (depende de T114)
- [X] T116 [P] [US5] Criar `ModerationAction` e a migração em `backend/apps/curation/models.py`. Campos (data-model.md): `ModerationAction.id`, `ModerationAction.target_idea`, `ModerationAction.target_comment`, `ModerationAction.action`, `ModerationAction.justification`, `ModerationAction.actor`, `ModerationAction.actor_is_author`, `ModerationAction.created_at`
- [X] T117 [US5] Implementar ocultar e restaurar em `backend/apps/curation/services.py` e o e-mail em `backend/templates/emails/content_hidden.txt` (depende de T116)
- [X] T118 [P] [US5] Implementar conceder e revogar perfis em `backend/apps/accounts/services.py`, com proteção do último membro ativo, sem contar desativados, recusa de perfil a desativado e retirada sem essa proteção só para a eliminação de dados (FR-102) (com `select_for_update`)
- [X] T119 [US5] Implementar transições, reversão, histórico e moderação em `backend/apps/curation/api.py` e preencher `allowed_transitions` e `can_revert` em `backend/apps/ideas/schemas.py` (depende de T115, T117)
- [X] T120 [US5] Implementar `GET /users` e `/roles/*` em `backend/apps/accounts/api.py`, com a busca só de ativos e `409 user_inactive` (depende de T118)
- [X] T121 [P] [US5] Implementar o diálogo acessível de confirmação, com justificativa opcional ou obrigatória, em `frontend/src/app/shared/confirm-dialog/` (FR-072)
- [X] T122 [US5] Implementar curadoria, moderação e histórico em `frontend/src/app/features/curation/` e as ações na página da ideia e nos comentários (depende de T121, T119)
- [X] T123 [US5] Implementar a tela de perfis em `frontend/src/app/features/roles/`, com a indicação "desativado" na lista de membros (depende de T121, T120)

**Checkpoint**: US1 a US5 funcionam.

---

## Phase 8: User Story 6 - Painel da Gestão (Priority: P6)

**Goal**: ranking, indicadores, notas da IA ao lado da comunidade e priorização pela Gestão.

**Independent Test**: cenário 6 do quickstart.

### Tests for User Story 6 ⚠️

- [X] T124 [P] [US6] Testes exaustivos do papel Gestão em `backend/tests/unit/test_lifecycle_management.py`: só `PRIORITIZED`, encerramento e revelação no mesmo ato, usuário com os dois perfis e `as_role`, priorização da própria ideia, reversão pelo Laboratório (FR-086 a FR-088)
- [X] T125 [P] [US6] Testes de `MANAGEMENT_PRIORITIZED` em `backend/tests/integration/test_prioritization_notifications.py`: autor e cada membro do Laboratório, exceto quem priorizou (FR-073)
- [X] T126 [P] [US6] Testes das consultas em `backend/tests/integration/test_dashboard_queries.py`: ranking igual ao catálogo, contagem por status, participação por período e participantes distintos, "sem avaliação da IA" (FR-081 a FR-084)
- [X] T127 [P] [US6] Testes de contrato de `/dashboard/*` em `backend/tests/contract/test_dashboard_api.py`: `403` sem perfil e após revogação, e sugestões da IA ausentes (FR-025, FR-080); e da priorização pela Gestão em `backend/tests/contract/test_prioritization_api.py`: `as_role`, `can_prioritize`, `403` e `409`
- [X] T128 [P] [US6] Testes de anonimato do painel para Gestão sem Laboratório em `backend/tests/anonymity/test_dashboard.py` (FR-085)
- [X] T129 [P] [US6] Testes Vitest em `frontend/src/app/features/dashboard/dashboard.spec.ts` e, para o botão "Priorizar" da página da ideia, em `frontend/src/app/features/idea/prioritize.spec.ts`
- [X] T130 [P] [US6] Teste E2E com axe em `frontend/e2e/us6-dashboard.spec.ts`

### Implementation for User Story 6

- [X] T131 [US6] Acrescentar a transição da Gestão em `backend/apps/ideas/lifecycle.py` e o e-mail em `backend/templates/emails/management_prioritized.txt`
- [X] T132 [US6] Aceitar a Gestão e `as_role` em `POST /ideas/{id}/transitions` em `backend/apps/curation/api.py` e preencher `can_prioritize` em `backend/apps/ideas/schemas.py` (depende de T131)
- [X] T133 [P] [US6] Implementar as consultas em `backend/apps/dashboard/queries.py`, com a ordenação de T101 e a avaliação `DONE` mais recente de cada ideia
- [X] T134 [US6] Implementar as rotas do painel em `backend/apps/dashboard/api.py` e `backend/apps/dashboard/schemas.py` (depende de T133)
- [X] T135 [US6] Implementar `/painel` em `frontend/src/app/features/dashboard/`: ranking, contagens, período, aviso da IA e priorização com confirmação (depende de T134, T132)
- [X] T136 [US6] Acrescentar "Priorizar" à página da ideia em `frontend/src/app/features/idea/` (depende de T132)

**Checkpoint**: todas as histórias funcionam.

---

## Phase 9: Painel de Emergência, Retenção e Incidentes

**Purpose**: requisitos obrigatórios que não pertencem a uma única história (FR-007, FR-089, FR-094, FR-102, FR-106, FR-107, FR-110)

**Independent Test**: cenários 7, 9 e 11 (parte do Keycloak local) do quickstart.

### Tests

- [X] T137 [P] Testes de acesso em `backend/tests/anonymity/test_admin_access.py`: sem sessão vai ao OIDC, `403` para Servidor, Laboratório e Gestão, acesso definido pelo e-mail, perda de acesso ao sair da configuração ou ser desativado, "Sair" do painel que leva a `/saida`, e API sem mudança para quem tem acesso (FR-007, FR-009, research R11)
- [X] T138 [P] Testes das alterações em `backend/tests/integration/test_emergency_admin.py`: `LogEntry` em toda inclusão, alteração e exclusão, inclusive em lote; em `StatusChange` e `ModerationAction`, só `justification` editável, sem inclusão nem exclusão, e `LogEntry` sem o texto antigo; `RoleGrant` somente leitura, sem inclusão nem exclusão; ideia publicada e comentário sem exclusão, mas com textos e `AIEvaluation.suggestions` editáveis e anexos excluíveis; registro somente leitura e sem nome, e-mail, título ou texto em `object_repr` e `change_message`; totais corretos após mexer em `Vote`; perfis com `RoleGrant` e último membro ativo protegido, sem contar desativados; `User` sem exclusão; `oidc_sub`, `username`, `email` e `full_name` somente leitura; `AccessRefusal` sem inclusão nem alteração, mas com exclusão; arquivo apagado com o anexo (FR-005, FR-007, FR-089, FR-103)
- [X] T139 [P] Testes da retenção em `backend/tests/integration/test_notification_retention.py`: enviados, nunca entregues e prazo configurável; o *job* diário, ao apagar e-mails e recusas vencidos, preserva ideias publicadas, votos, comentários e registros de auditoria antigos (FR-094, FR-103)
- [X] T159 [P] Testes da retenção das recusas em `backend/tests/integration/test_access_refusal_retention.py`: apagadas depois de `ACCESS_REFUSAL_RETENTION_DAYS`, mais recentes mantidas e prazo configurável (FR-107)
- [X] T160 [P] Testes da ação "Eliminar dados pessoais" em `backend/tests/integration/test_erase_personal_data.py`: nome, login e e-mail trocados pelos valores neutros de data-model.md, também ao aplicá-la a vários usuários; usuário desativado, que não consegue entrar de novo; `Notification` destinadas a ele apagadas, e as de outros destinatários mantidas; rascunhos apagados com anexos e arquivos; `oidc_sub`, ideias publicadas e votos mantidos; perfis retirados com `RoleGrant`, também do último membro ativo do Laboratório, e não recuperados ao reativar a pessoa; nada muda sem confirmação, e a página lembra de informar a pessoa e de retirar o e-mail das listas e avisa se ela é o último membro ativo do Laboratório; `LogEntry` gravado sem os valores antigos; ação restrita a quem acessa o painel (FR-102, research R14)
- [X] T163 [P] Testes da ação "Liberar e-mail" em `backend/tests/integration/test_release_email.py`: e-mail e login trocados pelos valores neutros de data-model.md; usuário desativado; `oidc_sub`, nome, ideias (inclusive rascunhos), votos e perfis mantidos; só as `Notification` não enviadas a ele apagadas; `LogEntry` sem os valores antigos; pessoa antes recusada entra como usuário novo, sem os perfis antigos; nada muda sem confirmação, e a página lembra de conferir a identidade e avisa quando o e-mail está em `LAB_INITIAL_MEMBERS` ou `EMERGENCY_ADMIN_USERS` ou a pessoa é o último membro ativo do Laboratório; ação restrita a quem acessa o painel (FR-110, research R11)

### Implementation

- [X] T140 Implementar o `AdminSite` com acesso calculado, login OIDC, saída que leva a `/saida`, sem troca de senha e com a faixa de aviso em `backend/config/admin_site.py` e `backend/templates/admin/base_site.html`, e a rota `/admin/` em `backend/config/urls.py` (FR-007)
- [X] T141 Registrar todos os modelos nos `admin.py` de `backend/apps/*/`, com votos e perfis passando pelos serviços de T080 e T118, sem servir o conteúdo dos anexos, e com o `__str__` de cada modelo só com tipo e id (FR-007, research R11; depende de T140). Incluir `AccessRefusal` e deixar somente leitura os campos de identidade do `User`. Em `StatusChange` e `ModerationAction`, deixar editável só `justification`; deixar `RoleGrant` somente leitura; e impedir a exclusão de ideias publicadas e comentários (FR-089)
- [X] T142 Registrar o `LogEntry` somente leitura em `backend/config/admin_site.py`. Campos (data-model.md): `LogEntry.user`, `LogEntry.content_type`, `LogEntry.object_id`, `LogEntry.object_repr`, `LogEntry.action_flag`, `LogEntry.change_message`, `LogEntry.action_time` (depende de T140)
- [X] T161 [P] Implementar a exclusão das recusas vencidas em `backend/apps/accounts/retention.py` (FR-107, research R14)
- [X] T162 Implementar a ação "Eliminar dados pessoais" em `backend/apps/accounts/admin.py`, com desativação, exclusão das `Notification` e dos rascunhos da pessoa, retirada dos perfis pelo serviço de T118 e página de confirmação com os lembretes e o aviso de último membro ativo do Laboratório (FR-102, research R14; depende de T141)
- [X] T164 Implementar a ação "Liberar e-mail" em `backend/apps/accounts/admin.py`, com página de confirmação com os lembretes e avisos de T163 (FR-110, research R11; depende de T162)
- [X] T143 Implementar o *job* diário de retenção em `backend/apps/notifications/tasks.py`, que apaga os e-mails vencidos e chama a exclusão das recusas (FR-094, FR-107; depende de T161)
- [X] T144 [P] Escrever `docs/incidentes.md` com conter, registrar e comunicar para os dois casos de FR-106, e o passo a passo da TI para FR-089 (editar textos, inclusive sugestões da IA, e excluir anexos, sem excluir a ideia ou o comentário), FR-102 (ação "Eliminar dados pessoais", com aviso prévio à pessoa, tratamento de textos e recusas à parte e retirada do e-mail das listas da configuração), FR-110 (conferência da identidade, "Liberar e-mail" e nova concessão de perfis) e contas de setor (FR-001)

**Checkpoint**: todos os requisitos funcionais da spec estão implementados.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T145 [P] Teste que compara todas as rotas e schemas do OpenAPI gerado com contracts/api.md em `backend/tests/contract/test_openapi.py`
- [X] T146 [P] Teste que falha se alguma rota do OpenAPI não estiver coberta pela suíte de anonimato em `backend/tests/anonymity/test_route_coverage.py`
- [X] T147 [P] Teste E2E de axe em todas as telas, inclusive erros e diálogos, em `frontend/e2e/a11y.spec.ts` (FR-093, SC-010)
- [X] T148 [P] Escrever os ADRs de busca FTS, sessão OIDC com provedor configurável, entrega de anexos, política de anonimato, Agno com LiteLLM e painel de emergência em `docs/adr/` (research R10)
- [X] T149 [P] Escrever `README.md`: visão geral, como subir e testar, variáveis de ambiente, como configurar cada provedor de login, links para ADRs e incidentes
- [X] T150 Corrigir, sempre a partir de um teste que falha, o que T145, T146 e T147 revelarem em `backend/` e `frontend/`
- [X] T151 Executar os cenários 1 a 9 e a parte do Keycloak local do 11 de `specs/001-catalogo-ideias-mvp/quickstart.md` e registrar o resultado em `docs/validacao-mvp.md`, com a conferência de que telas, e-mails, mensagens de erro e painel de emergência estão em português do Brasil (FR-092), e separando o que exige verificação humana (leitor de tela e roteiro eMAG)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup → Foundational → US1 (P1) ─┬→ US2 (P2) ─┐
                                 ├→ US3 (P3) ─┼→ US5 (P5) → US6 (P6) → Fase 9 → Fase 10
                                 └→ US4 (P4) ─┘
```

### User Story Dependencies

- **US1**: só depende da Foundational.
- **US2, US3 e US4**: usam a API e a página da ideia da US1. São independentes entre si e podem ser testadas com ideias criadas por factories.
- **US5**: modera comentários (US3) e verifica votos congelados e reabertos (US2). Não depende da US4.
- **US6**: usa as rotas de transição, o e-mail de status e o diálogo da US5, a ordenação da US4 e os votos e comentários de US2 e US3.
- **Fase 9**: o painel usa os serviços de voto (US2) e de perfis (US5). A retenção (T139, T143, T159, T161) e T144 só dependem da Foundational.

### Within Each User Story

- Testes escritos e falhando → modelos → serviços → API → interface.
- Tarefas sem [P], ou com "depende de", esperam as anteriores.
- US2 e US3 alteram `backend/apps/community/`, `backend/tests/factories.py` e a página da ideia: se feitas em paralelo, coordenar a ordem das migrações e a integração.

### Parallel Opportunities

- Setup: T002 junto com T001; depois T005, T006, T007 e T008.
- Todos os testes marcados [P] dentro de cada fase.
- Depois da US1: US2, US3 e US4 por pessoas diferentes.

---

## Parallel Examples

```text
US1: testes T038 a T052 juntos; depois T053, T054, T055, T056, T057, T063 e T067
US2: testes T072 a T077 juntos; depois T078 (backend) e T082 (frontend)
US3: testes T084 a T088 juntos; depois T089 e T090
US4: testes T094 a T099 juntos; depois T100 e T102
US5: testes T104 a T113 juntos; depois T114, T116, T118 e T121
US6: testes T124 a T130 juntos; depois T131 e T133
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Concluir Setup e Foundational.
2. Concluir a US1.
3. **Parar e validar** com o cenário 1 do quickstart. Serve para demonstração, não para produção.

### Incremental Delivery

Acrescentar uma história por vez, na ordem US2 → US3 → US4 → US5 → US6, validando o cenário correspondente do quickstart em cada checkpoint. Uso em produção só depois das Fases 9 e 10 e dos portões abaixo.

### Portões de implantação (decisões humanas, fora das tarefas)

- Quickstart, cenário 10, com o modelo real, aprovado por duas pessoas do Laboratório, antes de ligar a IA.
- Confirmação sobre o provedor externo de IA, com avaliação do encarregado de dados.
- Aceite da TI quanto à ausência de antivírus.
- Canal do encarregado de dados definido em `PRIVACY_CONTACT`.
- Cliente do catálogo cadastrado no realm TRE-PI do Keycloak, com o backend alcançando os endereços de token e JWKS, o endereço de volta da saída `{APP_BASE_URL}/?saiu=1` cadastrado exatamente assim (*Valid post logout redirect URIs*; sem ele, "Sair" termina num erro do Keycloak), e quickstart, cenário 11, "Keycloak de produção", aprovado em homologação (FR-009, FR-108, ADRs 0007 e 0008).
- Aceite da TI quanto às contas de setor ainda não identificadas.
- Em homologação, 95% de pelo menos 20 avaliações da IA (`requested_at` a `completed_at`) e de 20 e-mails (`created_at` a `sent_at`) em até 5 minutos (SC-004, SC-005). Conferir a chegada por amostra, pois `sent_at` marca o envio, não o recebimento.

A antiga confirmação da TI de que ninguém altera o próprio e-mail no Keycloak deixou de ser portão: o e-mail editável pela pessoa é risco aceito, com o registro de cada troca ([ADR 0009](../../docs/adr/0009-padrao-keycloak-tre-pi.md), FR-102).

---

## Notes

- Fazer commit a cada tarefa ou grupo lógico, com todos os testes passando.
- Revisar em cada mudança os itens obrigatórios da constituição: anonimato, dados enviados à IA, anexos e acessibilidade.
- Não marcar itens de `checklists/`; eles pertencem a quem revisa.

## Phase 11: Convergence

Login somente pelo Keycloak (ADR 0007, research R2). Testes antes da implementação: T165 a T167 e T171 falham até T168 a T170 e T172.

- [X] T165 [P] Ajustar `backend/tests/unit/test_settings.py`: remover `test_google_addresses_are_fixed` e os testes de `OIDC_PROVIDER`; testar que a aplicação não inicia sem `OIDC_ISSUER` ou algum `OIDC_OP_*`, mesmo com um `OIDC_PROVIDER=google` que tenha sobrado no ambiente, per FR-108 (contradicts)
- [X] T166 [P] Ajustar `backend/tests/integration/test_oidc_providers.py` e `backend/tests/integration/test_session.py`: remover os casos do Google, manter os do Keycloak, garantir que a claim `hd` não muda o resultado e que "Entrar com outra conta" sempre usa `prompt=login`; remover a fixture `google` de `backend/tests/conftest.py`, `GOOGLE_ENV` de `backend/tests/support/oidc.py` e `OIDC_PROVIDER` de `backend/tests/support/settings.py`, per FR-001, FR-109 (contradicts)
- [X] T167 [P] Ajustar `backend/tests/contract/test_openapi.py` e `backend/tests/contract/test_session_api.py`: `ConfigOut` sem `login_provider` e sem parametrização por provedor, per contracts/api.md `GET /config` (contradicts)
- [X] T168 Remover `OIDC_PROVIDER` e o ramo do Google de `backend/config/settings.py`, exigindo sempre `OIDC_ISSUER` e `OIDC_OP_*` (depende de T165), per FR-108 (contradicts)
- [X] T169 Remover as regras do Google de `backend/apps/accounts/oidc.py` (`hd`, `email_verified`, `SWITCH_ACCOUNT_PROMPT`, docstring e comentários) e usar `prompt=login` fixo em `backend/apps/accounts/views.py` (depende de T166, T168), per FR-001, FR-109 (contradicts)
- [X] T170 Remover `login_provider` de `backend/apps/accounts/schemas.py` e `backend/apps/accounts/api.py` (depende de T167, T168), per contracts/api.md `GET /config` (contradicts)
- [X] T171 [P] Ajustar os testes Vitest `frontend/src/app/features/access/access.spec.ts` e `frontend/src/app/features/privacy/privacy.spec.ts`: textos fixos do login único do TRE-PI no botão "Entrar", no aviso de saída e em "Como você entra", também antes de `GET /config` responder, e nenhum texto citando o Google, per FR-100, FR-108 (contradicts)
- [X] T172 Remover `LoginProvider` e `login_provider` de `frontend/src/app/core/api.types.ts` e `frontend/src/testing/session.ts`, e trocar os `switch` de `frontend/src/app/shared/login-link.ts`, `frontend/src/app/shared/account-notice.ts` e `frontend/src/app/features/privacy/privacy.html` por textos fixos (depende de T170, T171), per FR-100, FR-108 (contradicts)
- [X] T173 [P] Remover `OIDC_PROVIDER` e as menções ao Google de `.env.example`, per quickstart (pré-requisitos) (partial)
- [X] T174 [P] Atualizar `README.md` (tabela de componentes, variável `OIDC_PROVIDER`, seção "Google Workspace", texto sobre o cenário "Google real") e `CLAUDE.md` (fixture `google`), per plan: login, ADR 0007 (partial)
- [X] T175 Validar: `pytest` completo, inclusive a pasta `tests/anonymity` inteira, `ruff check` e `ruff format --check`, `ng test`, `npm run lint`, `npm run format:check`, E2E `@a11y` e o cenário 11 do quickstart, passos 1 a 7 (depende de T165 a T174), per quickstart §11 (partial)

## Phase 12: Convergence

Saída que encerra também a sessão do Keycloak, página inicial pública e catálogo em `/ideias` (FR-009, research R2, "Sessão e saída"). Testes antes da implementação: T177 a T182 falham até T183 a T188, T191 até T192 e T193 até T194. Vale a posição no documento, não o número: T190 é a última.

- [X] T176 CRITICAL: criar `docs/adr/0008-saida-encerra-sessao-keycloak.md` (saída pelo `end_session_endpoint` com `id_token_hint`, tela de confirmação própria, página inicial pública, alternativas de research R2), acrescentá-la à tabela de `docs/adr/README.md` e mudar só a situação das ADRs 0002 e 0006 para "Substituída em parte por 0008", per Constitution VI (missing)
- [X] T177 [P] Testar em `backend/tests/unit/test_settings.py` que a aplicação não inicia sem `OIDC_OP_END_SESSION_ENDPOINT`, e acrescentar a variável a `backend/tests/support/settings.py` e `backend/tests/support/oidc.py`, per FR-009, research R2 (missing)
- [X] T178 [P] Reescrever os testes de saída em `backend/tests/integration/test_session.py`: `POST /oidc/logout/` encerra a sessão e redireciona ao `end_session_endpoint` com `client_id`, `post_logout_redirect_uri={APP_BASE_URL}/?saiu=1` e o `id_token_hint` do login, também depois de trocar de usuário na mesma sessão e com a pessoa desativada; sem sessão, redireciona sem `id_token_hint`; `GET` responde `405` e falta de CSRF, `403`; o ID token não aparece em `GET /me` nem nos logs; o login sem `next` leva a `/ideias`, também em `backend/tests/integration/test_oidc_login.py` e `backend/tests/integration/test_oidc_providers.py`, que hoje esperam `/`, per FR-009, FR-104, contracts/api.md "Login e saída" (contradicts)
- [X] T179 [P] Ajustar `backend/tests/anonymity/test_admin_access.py`: `POST /admin/logout/` leva a `/sair` sem encerrar a sessão, `GET` continua `405`, e "Ir para o catálogo" aponta para `/ideias`, per FR-009, research R11 (contradicts)
- [X] T180 [P] Testar em `backend/tests/integration/test_notification_retention.py` que o *job* diário apaga as sessões expiradas e mantém as válidas, per research R2 "Limpeza das sessões" (missing)
- [X] T181 [P] Escrever os testes Vitest: página inicial em `frontend/src/app/features/home/home.spec.ts` (não inicia o login; "Entrar" sem sessão; botão para `/ideias` com sessão; "Você saiu" só com `?saiu=1` e sem sessão); `/sair` em `frontend/src/app/features/access/access.spec.ts` (aviso, "Confirmar" por POST com o CSRF atual, "Cancelar" que volta à página anterior ou, sem ela, vai a `/ideias` ou a `/`); e ajustar `frontend/src/app/app.spec.ts`, `frontend/src/app/core/core.spec.ts`, `frontend/src/app/features/catalog/catalog.spec.ts` e `frontend/src/app/features/roles/roles.spec.ts` para `/ideias`, o "Sair" que abre `/sair` e o aviso de sessão terminada, per FR-009 (missing)
- [X] T182 [P] Ajustar os testes E2E em `frontend/e2e/`: em `access.spec.ts`, cancelar mantém a sessão, confirmar mostra "Você saiu" sem tela do Keycloak e a entrada seguinte pede senha, e o "Sair" do painel segue o mesmo fluxo; em `a11y.spec.ts`, axe em `/`, `/?saiu=1` e `/sair` no lugar de `/saida`; trocar os endereços antigos em `privacy.spec.ts`, `a11y.spec.ts`, `us4-catalog.spec.ts`, `us5-curation.spec.ts` e `us6-dashboard.spec.ts`, que usam `/` para entrar ou para o catálogo; em `support/session.ts`, `signIn` passa a abrir `/ideias` por padrão e a esperar o **link** "Sair", no lugar do botão, per FR-009, FR-093, quickstart §11 (missing)
- [X] T183 Exigir `OIDC_OP_END_SESSION_ENDPOINT`, fixar `OIDC_STORE_ID_TOKEN = True` e mudar `LOGIN_REDIRECT_URL` para `/ideias` em `backend/config/settings.py`; acrescentar a variável, com o endereço público do Keycloak, a `.env.example` (depende de T177), per FR-009, research R2 (missing)
- [X] T184 Guardar o ID token na sessão, depois de `auth.login()`, em `backend/apps/accounts/oidc.py` e `backend/apps/accounts/views.py`, e fazer o `LogoutView` ler o token, encerrar a sessão e redirecionar ao Keycloak em todos os casos, mesmo sem usuário autenticado (depende de T178, T183), per FR-009, research R2 (contradicts)
- [X] T185 Fazer o "Sair" do painel redirecionar a `/sair` sem encerrar a sessão e mudar `site_url` para `/ideias` em `backend/config/admin_site.py` (depende de T179), per FR-009, research R11 (contradicts)
- [X] T186 Executar o `clearsessions` do Django em `apply_retention`, em `backend/apps/notifications/tasks.py`, corrigindo a docstring que diz o que é apagado (depende de T180), per research R2 "Limpeza das sessões" (missing)
- [X] T187 Criar a página inicial em `frontend/src/app/features/home/`, com o conteúdo definido em FR-009, e mover o catálogo para `/ideias` em `frontend/src/app/app.routes.ts`; ajustar o menu em `app.ts` e `app.html` (comparação exata para `/ideias`) e os links ao catálogo em `features/idea/idea.html`, `features/access/forbidden.ts`, `features/access/not-found.ts` e `features/roles/roles.ts` (depende de T181), per FR-009 "Página inicial" (missing)
- [X] T188 Criar a tela `/sair` em `frontend/src/app/features/access/`, remover `signed-out.ts` e a rota `/saida`, fazer o "Sair" de `frontend/src/app/app.html` virar um link que abre `/sair` e mudar `shared/account-notice.ts` e `shared/session-expired.ts` para orientar a usar "Sair" em computador compartilhado (depende de T181, T184, T187), per FR-009 "Saída" (missing)
- [X] T189 [P] Atualizar `README.md` (variável `OIDC_OP_END_SESSION_ENDPOINT` e endereço de volta `{APP_BASE_URL}/?saiu=1` no cliente do Keycloak) e `docs/incidentes.md` (o "Sair" do painel encerra também a conta institucional), per Constitution VI, research R2 (partial)
- [X] T191 [P] Testar o nome Castanha no cabeçalho e no título das páginas em `frontend/src/app/app.spec.ts`, na página de privacidade em `frontend/src/app/features/privacy/privacy.spec.ts` e no título do painel em `backend/tests/anonymity/test_admin_access.py`, per spec: Clarifications 2026-12-21 (missing)
- [X] T192 Trocar "Catálogo de Ideias de Inovação" por "Castanha" em `frontend/src/index.html`, `frontend/src/app/app.config.ts`, `frontend/src/app/app.html`, `frontend/src/app/features/privacy/privacy.html`, `backend/config/admin_site.py` e `backend/config/api.py`, e no nome do cliente em `infra/keycloak/tre-pi-realm.json` (depende de T185, T188, T191), per spec: Clarifications 2026-12-21 (missing)
- [X] T193 [P] Testar em `frontend/src/app/features/catalog/catalog.spec.ts` que "Mostrar também as ocultadas" só aparece ao Laboratório, vem desmarcada, fica no endereço (`ocultadas=1`) e envia `include_hidden=true`, e que o parâmetro é ignorado para os demais; e, em `frontend/e2e/us5-curation.spec.ts` e `frontend/e2e/a11y.spec.ts`, que o Laboratório encontra e restaura uma ideia ocultada por ela, com axe, per FR-050, FR-075 (missing)
- [X] T194 Acrescentar a opção a `frontend/src/app/features/catalog/catalog.ts` e `include_hidden` a `CatalogQuery` em `frontend/src/app/core/ideas-api.ts` (depende de T187, T193), per FR-050, FR-075 (missing)
- [X] T190 Validar: `pytest` completo, inclusive a pasta `tests/anonymity` inteira, `ruff check` e `ruff format --check`, `ng test`, `npm run lint`, `npm run format:check`, E2E completo e quickstart §5, passo 8, §9, passo 8, e §11, passos 1 a 7, com o contêiner `keycloak` recriado para importar o realm novo (depende de T176 a T189 e T191 a T194), per quickstart §11 (partial)

## Phase 13: Keycloak local como o de produção

Padrão do Keycloak do TRE-PI (ADR 0009, research R2, "Uso em produção" e "Keycloak local imitando a produção"; FR-100, FR-102, FR-111). Testes antes da implementação: T196 falha até T201, T199 até T202, T200 até T203 e T204 até T205. T198 descreve o que já deve valer hoje e passa de início: protege FR-111 contra regressões.

- [X] T195 [P] Tirar o portão "Confirmação da TI de que ninguém altera o próprio e-mail no Keycloak" de "Portões de implantação" neste `specs/001-catalogo-ideias-mvp/tasks.md`, citando o ADR 0009 no lugar, per spec: Assumptions "Condições para a implantação" (contradicts)
- [X] T196 [P] Testar o realm local em `backend/tests/unit/test_keycloak_realm.py`, que lê `infra/keycloak/tre-pi-realm.json` montado só para leitura em `/infra/keycloak` no `x-backend` de `compose.yaml`: escopos padrão (`acr`, `email`, `profile`, `roles`, `web-origins`) e opcionais (`address`, `phone`, `offline_access`, `microprofile-jwt`) do cliente `castanha`; `profile` com os mapeadores `cpf` e `vinculoTre`, de atributo do usuário, com `id.token.claim` ligado; opções da aba Login (registro off, esqueci a senha on, lembrar-me off, login com e-mail on, e-mails duplicados off, verificar e-mail off, editar username off); *SSO Session Idle* 1800 s, *SSO Session Max* 36000 s, *Access Token Lifespan* 600 s, RS256; localização `pt-BR`; `email` editável por `user` e `admin`; `cpf` e `vinculoTre` declarados no user profile, editáveis só por `admin`; os seis usuários com `cpf` de 11 dígitos e dígitos verificadores inválidos e com `vinculoTre`, per research R2 "Keycloak local imitando a produção" (missing)
- [X] T197 [P] Fazer o provedor OIDC falso emitir `cpf` e `vinculoTre` por padrão em `backend/tests/support/oidc.py`, com valores fictícios distintos dos do realm, per research R2 "Keycloak local imitando a produção" (missing)
- [X] T198 [P] Testar que o Castanha não grava nem mostra CPF nem `vinculoTre` (depende de T197): em `backend/tests/integration/test_oidc_identity.py`, depois do login, nenhum campo do `User` (data-model.md `User`) contém esses valores e `GET /api/v1/me` não os traz; em `backend/tests/integration/test_log_privacy.py`, com logs em `DEBUG`, nenhum registro do login e da saída tem o CPF; em `backend/tests/anonymity/test_admin_access.py`, a página do usuário no painel não mostra o CPF e o modelo `Session` não está registrado no admin, per FR-002, FR-104, FR-111 (missing)
- [X] T199 [P] Testar o registro de troca de e-mail em `backend/tests/integration/test_oidc_identity.py`: usuário ativo que entra com outro e-mail tem o cadastro atualizado e ganha um `EmailChange` (data-model.md `EmailChange.user`, `EmailChange.created_at`), sem os e-mails; mesmo e-mail com outra caixa, primeiro acesso, entrada recusada por FR-108 e usuário desativado não geram registro; em `backend/tests/integration/test_emergency_admin.py`, o `EmailChange` aparece só à TI, somente leitura, sem inclusão, alteração nem exclusão, e fica após "Eliminar dados pessoais", per FR-102, FR-103 (missing)
- [X] T200 [P] Testar que as sessões da pessoa são apagadas na hora, e só as dela: ao desativá-la no painel em `backend/tests/integration/test_emergency_admin.py`, em "Liberar e-mail" em `backend/tests/integration/test_release_email.py` e em "Eliminar dados pessoais" em `backend/tests/integration/test_erase_personal_data.py`; salvar no painel sem mudar `is_active` não apaga nada, per FR-111, research R2 "Sessões apagadas na hora" (missing)
- [X] T201 Refazer `infra/keycloak/tre-pi-realm.json` como a produção (depende de T196): partir da exportação de um realm novo do Keycloak 24.0.4 para ter todos os `clientScopes` padrão; acrescentar ao `profile` os mapeadores `cpf` e `vinculoTre`; ajustar o cliente `castanha` (escopos padrão e opcionais, *Front channel logout*), as opções de login, sessões, tokens e localização, o user profile e o `smtpServer` apontando para o `mailpit`; dar `cpf` e `vinculoTre` fictícios aos seis usuários, mantendo ids, nomes, e-mails e senhas; recriar o contêiner `keycloak` e conferir, entrando como `servidor1`, que o ID token traz as duas *claims*, per research R2 "Keycloak local imitando a produção" (contradicts)
- [X] T202 Criar o modelo `EmailChange` (data-model.md `EmailChange.user`, `EmailChange.created_at`) e a migração em `backend/apps/accounts/models.py` e `backend/apps/accounts/migrations/`; registrar a troca em `sign_in`, na mesma transação da atualização, em `backend/apps/accounts/oidc.py`; registrar no painel, somente leitura, em `backend/apps/accounts/admin.py` (depende de T199), per FR-102, FR-103 (missing)
- [X] T203 Criar `end_sessions(user)` em `backend/apps/accounts/services.py`, que percorre as sessões não vencidas e apaga as do usuário, e chamá-la em `erase_personal_data` e `release_email` do mesmo arquivo e no `save_model` de `backend/apps/accounts/admin.py` quando `is_active` passa de `true` para `false` (depende de T200), per FR-111, research R2 "Sessões apagadas na hora" (missing)
- [X] T204 [P] Testar em `frontend/src/app/features/privacy/privacy.spec.ts` que a página de privacidade informa que o login envia também o CPF, o vínculo com o TRE e outros dados do perfil, que o Castanha não os usa e os guarda só enquanto a sessão estiver aberta, e que cada troca de e-mail é registrada só com a pessoa e a data e hora, per FR-100, FR-102, FR-111 (missing)
- [X] T205 Acrescentar esse texto a `frontend/src/app/features/privacy/privacy.html` (depende de T204), per FR-100, FR-111 (missing)
- [X] T206 [P] Atualizar `README.md`: o realm de `infra/keycloak/` imita o de produção (escopos, `cpf` e `vinculoTre` fictícios, e-mail editável, sessões e tokens), a troca de e-mail na conta do Keycloak local, os valores de produção (`APP_BASE_URL`, `OIDC_ISSUER`, `OIDC_ALLOWED_DOMAINS`) e a lista de "Antes de ir para produção" sem a confirmação sobre o e-mail; em `.env.example`, um comentário com esses valores de produção no bloco do login, per ADR 0009, research R2 "Uso em produção" (partial)
- [X] T207 Validar: `pytest` completo, inclusive a pasta `tests/anonymity` inteira, com `--create-db` por causa da migração, `ruff check` e `ruff format --check`, `ng test`, `npm run lint`, `npm run format:check`, E2E completo, com o contêiner `keycloak` recriado para importar o realm novo, e o quickstart §11, passos 1 a 8 (depende de T195 a T206), per quickstart §11 (partial)
- [X] T208 Fazer o "Sair" do painel redirecionar a `{APP_BASE_URL}/sair` e o "Ir para o catálogo" apontar para `{APP_BASE_URL}/ideias`, endereços absolutos, em `backend/config/admin_site.py`, testado antes em `backend/tests/anonymity/test_admin_access.py`: com o painel aberto direto no backend (porta 8000, sem o nginx), os endereços relativos caíam no Django e davam 404, per FR-009 "Saída"
