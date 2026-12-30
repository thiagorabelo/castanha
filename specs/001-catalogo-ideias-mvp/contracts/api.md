# Contrato da API HTTP — v1

**Feature**: `001-catalogo-ideias-mvp` | **Data**: 2026-12-17, atualizado em 2026-12-21

A API é implementada com Django Ninja em `/api/v1`, com JSON em UTF-8. O OpenAPI gerado pelo
Ninja (`/api/v1/openapi.json`) é a fonte executável deste contrato, e os testes de contrato
comparam os dois.

## Convenções

- **Autenticação**: sessão Django obtida pelo fluxo OIDC (`/oidc/authenticate/` →
  Keycloak do TRE-PI → `/oidc/callback/`; `/oidc/logout/`). Ver "Login e saída". Todas as rotas `/api/v1/*` exigem sessão,
  exceto `GET /api/v1/config`. Métodos de escrita exigem o cabeçalho `X-CSRFToken`.
- **Erros**: `{"code": "<slug>", "message": "<texto pt-BR>"}`.
  - `401` sem sessão, sessão expirada ou usuário desativado (FR-009).
  - `403` sem perfil.
  - `404` recurso inexistente **ou não visível** (um rascunho alheio responde 404, sem revelar
    que existe).
  - `409` regra de estado (por exemplo, `voting_closed`, `discussion_closed`,
    `invalid_transition`, `idea_hidden`, `evaluation_not_allowed`, `last_lab_member`, `user_inactive`).
  - `413` arquivo grande demais.
  - `415` tipo de arquivo não permitido.
  - `422` validação (inclui `metadata_not_removable`).
- **Paginação**: `?limit=20&offset=0` (máx. 100). Resposta:
  `{"items": [...], "count": <total>}`.
- **Datas**: ISO 8601 com fuso.
- **Anonimato**: os campos marcados com 🔒 seguem a política de research R7. Quando o usuário
  não pode ver o dado, o campo vem `null`. Ele nunca é omitido de um jeito que permita inferir
  alguma coisa, e nenhum outro campo (ids, flags) permite deduzir o valor.

## Schemas

```text
AuthorOut        { id: uuid, name: str }
IdeaSummaryOut   { id, title, status, published_at, average: float|null,
                   vote_count: int, author: AuthorOut|null 🔒, is_hidden: bool* }
IdeaDetailOut    IdeaSummaryOut + { description, attachments: AttachmentOut[],
                   voting_open, discussion_open, editable**, my_vote: int|null,
                   can_vote: bool,
                   vote_block_reason: "VOTING_CLOSED"|"AUTHOR"|"LAB"
                                      |"FORMER_LAB"|null,
                   can_prioritize: bool, allowed_transitions: str[]***,
                   can_revert: bool***, content_version** }
AttachmentOut    { id, name: str 🔒(original p/ autor e Laboratório; display_name p/ os demais),
                   kind: "PDF"|"IMAGE"|"VIDEO", mime_type, size_bytes,
                   metadata_stripped: bool, download_url }
AIEvaluationOut  { status: "PENDING"|"RUNNING"|"DONE"|"FAILED", cost_score, feasibility_score,
                   execution_score, suggestions, skipped_attachments: str[],
                   outdated: bool, requested_at, completed_at,
                   disclaimer: "Avaliação gerada automaticamente por IA; é apenas uma orientação." }
CommentOut       { id, parent_id: uuid|null, hidden: bool, author: AuthorOut|null,
                   text: str|null, created_at, replies: CommentOut[] }
VoterOut         { id, name }                     // nunca inclui estrelas
StatusChangeOut  { from_status, to_status, actor: AuthorOut, actor_role, actor_is_author,
                   is_revert, justification, created_at }
UserOut          { id, name, email, is_lab, is_management, is_active }
```

`*` só para o Laboratório e o próprio autor; para os demais é sempre `false`, porque ideias
ocultas não lhes são entregues. `**` só para o autor (nos demais, `false`/`null`). `***` só para o Laboratório e a
Gestão.

`vote_block_reason` trata só de quem faz o pedido: é `null` se, e somente se, `can_vote` é `true`,
e `"AUTHOR"` só chega ao próprio autor. Ele segue a ordem de research R12.

## Endpoints

### Sessão e configuração

| Método e rota | Quem | Descrição |
|---------------|------|-----------|
| `GET /config` | público | Limites de anexos e tipos aceitos (FR-013): `{max_attachments, max_image_pdf_bytes, max_video_bytes, accepted_types[], privacy_contact, email_retention_days, access_refusal_retention_days, ai_provider_notice}`. `privacy_contact`, os dois prazos e `ai_provider_notice` alimentam a página de privacidade (FR-100, FR-102). Não há campo sobre o serviço de login: ele é sempre o Keycloak do TRE-PI, e os textos de entrada, saída e privacidade são fixos no frontend (FR-108, ADR 0007; o campo `login_provider` foi removido). |
| `GET /me` | autenticado | `UserOut` do usuário atual |

### Login e saída (fora da API)

Rotas do Django, fora do OpenAPI (FR-001, FR-009, FR-107 a FR-110, research R2).

| Método e rota | Comportamento |
|---------------|---------------|
| `GET /oidc/authenticate/` | Redireciona ao Keycloak do TRE-PI. Com `?trocar_conta=1`, pede para entrar de novo (`prompt=login`). |
| `GET /oidc/callback/` | Sucesso: abre a sessão e redireciona ao endereço pedido em `next` ou, sem ele, a `/ideias`. Recusa: nenhuma sessão é aberta, e redireciona a `/acesso-recusado?motivo=dominio\|cadastro\|desativado\|falha`. |
| `POST /oidc/logout/` | Exige CSRF. Encerra a sessão do catálogo e redireciona (`302`) ao `end_session_endpoint` do Keycloak, com `client_id`, `post_logout_redirect_uri={APP_BASE_URL}/?saiu=1` e, se a sessão ainda o tiver, `id_token_hint`. Sem sessão, redireciona do mesmo jeito, sem `id_token_hint`, e o Keycloak pode pedir confirmação. `GET` responde `405`. |

Telas públicas da SPA, que não iniciam o login sozinhas:

| Tela | Conteúdo |
|------|----------|
| `/` | Página inicial: apresentação e "Entrar" (com sessão, o botão leva a `/ideias`). Com `?saiu=1` e sem sessão, mostra "Você saiu". |
| `/sair` | Aviso de que a saída encerra também a conta institucional e as sessões em outros sistemas. "Confirmar" envia `POST /oidc/logout/`; "Cancelar" volta à página anterior. |
| `/acesso-recusado` | Motivo da recusa, conforme `motivo`. |
| `/privacidade` | Página de privacidade (FR-100). |

O catálogo fica em `/ideias` e exige sessão. O ID token nunca é entregue à SPA nem aparece na API. Só `motivo=dominio` grava um `AccessRefusal`. O e-mail recusado nunca aparece no endereço
nem na API.

### Ideias (US1, US4)

| Método e rota | Quem | Descrição / regras |
|---------------|------|--------------------|
| `GET /ideas` | autenticado | Catálogo (FR-050–053). Query: `q` (texto, máx. 200), `status` (um `IdeaStatus` ≠ DRAFT), `sort` = `rating` \| `published` (padrão `published`), `include_hidden` (só o Laboratório, `403` para os demais; inclui as ocultadas junto com as outras). Retorna `IdeaSummaryOut` paginado. Nunca inclui DRAFT. |
| `POST /ideas` | autenticado | Cria um rascunho `{title, description}` → `201 IdeaDetailOut`. Não envia nada à IA (FR-011, FR-015). |
| `GET /ideas/mine` | autenticado | Ideias do usuário em qualquer status, incluindo DRAFT e ocultas (FR-062). |
| `GET /ideas/{id}` | conforme visibilidade | `IdeaDetailOut`. Rascunho: só o autor. Oculta: o autor e o Laboratório. |
| `PATCH /ideas/{id}` | autor, DRAFT | `{title?, description?}`. Incrementa `content_version` e cancela a avaliação `PENDING`, se houver (FR-015); o mesmo vale ao incluir ou excluir anexos. `200 IdeaDetailOut` + `{evaluation_cancelled: bool}`, que é `true` só se esta edição cancelou um pedido. `409 not_editable` fora de DRAFT. |
| `DELETE /ideas/{id}` | autor, DRAFT | `204` (FR-021). |
| `POST /ideas/{id}/publish` | autor, DRAFT | → IN_REVIEW, `published_at` (FR-022). Funciona com a IA pendente ou indisponível. |

**Busca (`q`)**: PostgreSQL FTS com a configuração `pt_unaccent` sobre título e descrição
(research R1). Cada palavra é tratada como prefixo e as palavras são unidas por AND. A
consulta ignora maiúsculas, minúsculas e acentos, usa stemming em português e relaciona o
plural "-ões" ao singular "-ão". Ela não procura no nome do autor, em comentários ou em anexos. A ordenação continua a de `sort`. Uma consulta que
se reduz a vazio (só stopwords) retorna `items: []`.

**Ordenação `rating`**: média desc (ideias sem votos por último), depois `vote_count` desc e
`published_at` desc (FR-052).

### Anexos (US1)

| Método e rota | Quem | Descrição / regras |
|---------------|------|--------------------|
| `POST /ideas/{id}/attachments` | autor, DRAFT | `multipart/form-data` (`file`). Verifica o tipo pelo conteúdo, valida limites e remove metadados de PDF e imagem antes de gravar. `201 AttachmentOut` + `{warnings: ("SIGNATURE_REMOVED"\|"VIDEO_METADATA_KEPT")[], evaluation_cancelled: bool}`; `415 unsupported_type` (a mensagem lista os formatos aceitos); `413 file_too_large`; `409 too_many_attachments`; `422 metadata_not_removable` se os metadados de PDF ou imagem não puderem ser removidos (a mensagem diz o motivo e como corrigir; nada é gravado) (FR-028). |
| `DELETE /ideas/{id}/attachments/{aid}` | autor, DRAFT | `200 {evaluation_cancelled: bool}` (FR-015). |
| `GET /attachments/{aid}/download` | quem vê a ideia no momento do pedido; os demais recebem `404` | Streaming com suporte a `Range`. Cabeçalhos obrigatórios: `Content-Disposition: attachment; filename="<nome conforme quem pede>"`, `Content-Type: <tipo verificado>`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; sandbox`, `Cache-Control: private, no-store` (FR-014, FR-029). |

### Avaliação da IA (US1, US5, US6)

| Método e rota | Quem | Descrição / regras |
|---------------|------|--------------------|
| `GET /ideas/{id}/ai-evaluation` | autor, Laboratório | `AIEvaluationOut` da avaliação mais recente, em qualquer estado, ou `204` se não houver nenhuma. A Gestão vê só as notas, e só pelo painel, sem as sugestões (FR-025). Os demais recebem `404`. |
| `POST /ideas/{id}/ai-evaluation` | autor, em DRAFT; ou já publicada, se a avaliação mais recente for `FAILED` (FR-027) | Pede uma avaliação; é o único gatilho de envio à IA, usado pela caixa do formulário (depois de salvar e enviar os anexos) e pelo botão da página (FR-015). `202 AIEvaluationOut`. Se já houver uma em andamento, retorna a existente com `200` (FR-019). `409 evaluation_not_allowed` se a ideia estiver publicada e a avaliação mais recente não for `FAILED`. |

### Votos (US2)

| Método e rota | Quem | Descrição / regras |
|---------------|------|--------------------|
| `PUT /ideas/{id}/vote` | autenticado | `{stars: 1..5}` → `200 {average, vote_count, my_vote}`. `409 voting_closed` (fora de IN_REVIEW); `403 author_cannot_vote`; `403 lab_cannot_vote`; `403 former_lab_cannot_vote` (ideia publicada até a data da última saída do Laboratório) (FR-030–036). Idempotente. |
| `GET /ideas/{id}/voters` | quem vê a ideia | `VoterOut[]` paginado, ordenado por nome. Nunca inclui as estrelas (FR-035). |

### Comentários (US3)

| Método e rota | Quem | Descrição / regras |
|---------------|------|--------------------|
| `GET /ideas/{id}/comments` | quem vê a ideia | Árvore de `CommentOut`, do mais antigo ao mais recente. Comentário oculto: `hidden: true`, `author: null`, `text: null` (exceto para o Laboratório). Respostas preservadas. |
| `POST /ideas/{id}/comments` | autenticado | `{text, parent_id?}` → `201 CommentOut`. `409 discussion_closed` (FR-045). Gera notificações (FR-043, FR-044). |

### Curadoria e moderação (US5, US6)

| Método e rota | Quem | Descrição / regras |
|---------------|------|--------------------|
| `POST /ideas/{id}/transitions` | Laboratório, Gestão | `{to_status, as_role?: "LAB"\|"MANAGEMENT"}`. A confirmação é feita na interface (FR-072). `200 IdeaDetailOut`; `409 invalid_transition`; `409 idea_hidden` se a ideia estiver oculta (FR-071); `403` se o papel não permite. |
| `POST /ideas/{id}/transitions/revert` | Laboratório | `{justification}` (obrigatória, não vazia). `200`; `409 nothing_to_revert`; `409 idea_hidden` (FR-071, FR-088). |
| `GET /ideas/{id}/status-history` | Laboratório | `StatusChangeOut[]`. |
| `POST /ideas/{id}/hide` · `POST /ideas/{id}/restore` | Laboratório | `{justification}` obrigatória em `hide` (`422` sem ela) (FR-074, FR-075). |
| `POST /comments/{cid}/hide` · `POST /comments/{cid}/restore` | Laboratório | Idem. |

### Perfis (US5)

| Método e rota | Quem | Descrição / regras |
|---------------|------|--------------------|
| `GET /users?q=` | Laboratório | Busca usuários já registrados por nome ou login (`unaccent` + `icontains`; tabela pequena). Só usuários ativos (FR-004). |
| `GET /roles/lab` · `GET /roles/management` | Laboratório | Membros atuais (`UserOut[]`), inclusive desativados, com `is_active: false`. |
| `POST /roles/lab` · `POST /roles/management` | Laboratório | `{user_id}` → `201`. Registra um `RoleGrant`. `409 user_inactive` se o usuário estiver desativado (FR-004). |
| `DELETE /roles/lab/{uid}` · `DELETE /roles/management/{uid}` | Laboratório | `204`; `409 last_lab_member` se não restar nenhum membro ativo (FR-005). |

### Painel da Gestão (US6)

Todas as rotas abaixo aceitam Gestão **ou** Laboratório (FR-080); os demais recebem `403`.

| Método e rota | Descrição |
|---------------|-----------|
| `GET /dashboard/ranking` | `IdeaSummaryOut` + `{ai: {cost_score, feasibility_score, execution_score}\|null, ai_disclaimer}` paginado, na ordem `rating`, só ideias publicadas e não ocultas (FR-081, FR-084). `author` 🔒 conforme FR-085. |
| `GET /dashboard/status-counts` | `{<status>: int}` das ideias publicadas e não ocultas (FR-082). |
| `GET /dashboard/participation?from=YYYY-MM-DD&to=YYYY-MM-DD` | Padrão: o ano corrente. `{ideas_published, votes, comments, distinct_participants}` (FR-083). Conta votos pela data da última alteração. |

### Admin (fora da API)

`/admin/` é o Django admin, com HTML próprio, e não faz parte do OpenAPI (FR-007;
[contrato da 003](../../003-admin-prompt-ia/contracts/admin.md)).

| Quem acessa | Resposta |
|-------------|----------|
| Sem sessão | redireciona ao login OIDC; não há formulário de senha |
| Autenticado sem o perfil Laboratório: servidor, Gestão ou TI | `403` |
| "Sair" do admin (`POST /admin/logout/`) | redireciona a `/sair`, sem encerrar a sessão; a saída segue o fluxo de "Login e saída" (FR-009) |
| Ativo com perfil Laboratório, com ou sem Gestão | admin com todos os dados, inclusive as recusas de acesso (`AccessRefusal`), que só aparecem aqui; cada alteração gera um `LogEntry` |

## Matriz de visibilidade do autor (🔒)

A matriz vale para a API. Só o Laboratório acessa o admin (FR-007), que também mostra o autor. O acesso
a ele não muda a linha em que a pessoa se encaixa aqui. A TI sem perfil segue a linha do servidor.

| Quem pede ↓ / status da ideia → | IN_REVIEW, não revelado | IN_REVIEW, revelado (reaberta) | Demais status publicados |
|---------------------------------|-------------------------|--------------------------------|--------------------------|
| O próprio autor | vê | vê | vê |
| Laboratório | vê | vê | vê |
| Gestão (sem Laboratório) | **null** | vê | vê |
| Servidor | **null** | vê | vê |

Testes: `backend/tests/anonymity/` percorre todas as rotas acima e verifica que o nome, o
e-mail, o `sub` e o id do autor nunca aparecem nas células **null** (SC-006). A única ocorrência
legítima é `CommentOut.author` nos comentários que o próprio autor escreve, sem indicação de
autoria (FR-041, FR-042); um cenário separado cobre esse caso (research R7).
