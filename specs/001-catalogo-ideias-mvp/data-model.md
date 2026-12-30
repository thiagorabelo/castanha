# Data Model: Catálogo de Ideias de Inovação do TRE-PI — MVP

**Feature**: `001-catalogo-ideias-mvp` | **Data**: 2026-12-17, atualizado em 2026-12-30 | **Plano**: [plan.md](./plan.md)

Banco: PostgreSQL 18. Os nomes de tabelas e campos estão em inglês (constituição) e as
descrições, em português. Toda chave primária pública é UUID, para não expor a contagem nem a
ordem de criação. Os campos `created_at`/`updated_at` são omitidos quando óbvios.

## Visão geral

```text
User 1───* Idea 1───* Attachment
  │          │ 1───* AIEvaluation
  │          │ 1───* Vote *───1 User
  │          │ 1───* Comment *───1 User   (Comment.parent → Comment)
  │          │ 1───* StatusChange *───1 User (actor)
  │          │ 1───* ModerationAction (alvo: Idea ou Comment)
  │          └ 1───* Notification *───1 User (recipient)
  └ 1───* RoleGrant (subject, actor)

PromptVersion 1───* AIEvaluation   (PromptVersion.author → User)

AccessRefusal   (sem relação com User)
```

---

## User (`accounts.User`)

Modelo de usuário próprio (`AUTH_USER_MODEL`), criado no primeiro login OIDC (FR-002).

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| oidc_sub | varchar(255) | único, obrigatório; claim `sub` do provedor ativo; única chave usada para reconhecer a pessoa no login (research R2) |
| username | varchar(254) | único; `preferred_username` do Keycloak; atualizado a cada login |
| full_name | varchar(255) | obrigatório; atualizado a cada login |
| email | email (254) | obrigatório; institucional; em minúsculas; único (`UNIQUE` em `lower(email)`); atualizado a cada login; usado em `LAB_INITIAL_MEMBERS` |
| is_lab | bool | padrão `false`; perfil Laboratório |
| is_management | bool | padrão `false`; perfil Gestão |
| is_active | bool | padrão `true`; `false` bloqueia o acesso no pedido seguinte e o login (FR-009) |
| date_joined | timestamptz | |

- O sistema não guarda senha utilizável (`set_unusable_password`) nem outras claims (FR-002).
  `last_login` é desligado no modelo (research R2). CPF, `vinculoTre` e os demais dados extras do ID
  token nunca viram campos do `User` (FR-111).
- **Troca de e-mail no login** (FR-102): se um usuário ativo entra com e-mail diferente, o cadastro é
  atualizado e um `EmailChange` é criado na mesma transação.
- **Sessões apagadas na hora** (FR-111): ao passar `is_active` de `true` para `false` no admin, e nas
  ações "Eliminar dados pessoais" e "Liberar e-mail", as sessões não vencidas do usuário são
  apagadas (research R2).
- Acesso ao admin (FR-007): **calculado** a cada pedido, não armazenado: `is_active and is_lab`
  ([research da 003](../003-admin-prompt-ia/research.md), R301). Independe de `is_management` e da
  configuração.
- **Laboratório sem membro ativo** (FR-006): no login de um usuário ativo cujo e-mail está em
  `LAB_INITIAL_MEMBERS`, `is_lab` passa a `true`, com um `RoleGrant` sem `actor`. Havendo membro ativo, a
  lista só vale na criação do cadastro.
- **E-mail já cadastrado com outro `oidc_sub`** (FR-108): a entrada é recusada e nada é criado nem
  alterado.
- No admin, `oidc_sub`, `username`, `email` e `full_name` são somente leitura. A ação "Eliminar dados
  pessoais" (FR-102, research R14) troca os três últimos por valores neutros e únicos, desativa o usuário e apaga as
  `Notification` destinadas a ele e as suas ideias em `DRAFT`, com anexos, e
  retira `is_lab` e `is_management`, com um `RoleGrant` `REVOKE` para cada perfil que havia. A ação "Liberar e-mail" (FR-110, research R11) troca só `username` e
  `email`, desativa o usuário e apaga as `Notification` ainda não enviadas a ele. As duas mantêm `oidc_sub`
  e avisam quando atingem o último membro ativo do Laboratório.
- **Valores neutros**: `full_name` = `Usuário removido <8 primeiros hex do id>`, `username` =
  `removido-<id>` e `email` = `removido-<id>@removido.invalid`.
- Um usuário com `is_active=false` não aparece na busca nem recebe perfil (FR-004).
- Perfil Servidor = todo usuário autenticado (implícito).
- Invariante (FR-005): nenhuma remoção deixa o Laboratório sem usuário com `is_lab` e `is_active`. Ela é
  garantida pelo serviço de remoção (exceto na eliminação de dados, FR-102), com `select_for_update` sobre os membros do Laboratório.

## RoleGrant (`accounts.RoleGrant`)

Registro de concessões e revogações (FR-004, FR-005, FR-006). A aplicação nunca o altera. No
admin é somente leitura, sem inclusão nem exclusão; só o serviço de perfis o cria.

A saída mais recente do Laboratório é o último registro com `role=LAB` e `action=REVOKE` do
usuário. Ela define em quais ideias um ex-membro pode votar (FR-036, research R12). Índice:
`(subject, role, action, created_at DESC)`.

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| subject | FK User | quem recebe ou perde o perfil |
| role | enum `LAB`, `MANAGEMENT` | |
| action | enum `GRANT`, `REVOKE` | |
| actor | FK User, nulo | nulo = sistema (lista de FR-006, no primeiro acesso ou sem membro ativo) |
| created_at | timestamptz | |

## AccessRefusal (`accounts.AccessRefusal`)

Recusa de conta de fora dos domínios institucionais (FR-001, FR-107, research R2).

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| email | email (254) | o e-mail recusado, em minúsculas |
| created_at | timestamptz | data e hora da tentativa; indexado |

- Não guarda nome, `sub`, IP nem outro dado, e não cria `User`. Outros motivos de recusa não geram
  registro.
- Visível só no admin, sem inclusão nem alteração.
- **Retenção**: um *job* diário apaga o registro quando
  `created_at < agora - ACCESS_REFUSAL_RETENTION_DAYS` (padrão 90).

---

## EmailChange (`accounts.EmailChange`)

Registro de cada troca de e-mail percebida no login (FR-102, FR-103, research R2).

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| user | FK User, `PROTECT` | quem trocou o e-mail |
| created_at | timestamptz | data e hora do login com o novo e-mail; indexado |

- Não guarda o e-mail antigo nem o novo, nem outro dado do acesso.
- Criado só pelo `sign_in`. As trocas feitas pelas ações do admin ("Eliminar dados pessoais",
  "Liberar e-mail") já ficam no `LogEntry` e não geram `EmailChange`.
- No admin: somente leitura, sem inclusão, alteração nem exclusão.
- **Retenção**: como os demais registros de auditoria, enquanto o catálogo existir (FR-103). A
  eliminação de dados (FR-102) o mantém, porque ele só aponta para o cadastro, que fica neutro.

## Sessão (`django.contrib.sessions.Session`)

Modelo nativo do Django, sem campos novos. Cada sessão guarda o ID token inteiro
(`oidc_id_token`), com CPF, `vinculoTre` e os demais dados do perfil enviados pelo Keycloak, só para
a saída (FR-009, FR-111).

- Não é registrada no admin e nunca é entregue à SPA.
- Apagada: ao sair; na desativação, em "Liberar e-mail" e em "Eliminar dados pessoais"; e pelo
  `clearsessions` do *job* diário de retenção, no máximo 1 dia depois de vencer.

## Idea (`ideas.Idea`)

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| author | FK User (PROTECT) | obrigatório; **nunca serializado diretamente** (ver política) |
| title | varchar(150) | obrigatório, sem só espaços |
| description | text | obrigatório; máx. 10.000 caracteres (validado no schema e por `CHECK`) |
| status | enum (abaixo) | padrão `DRAFT` |
| content_version | int | começa em 1; +1 a cada edição de título, descrição ou anexos |
| published_at | timestamptz, nulo | preenchido ao publicar (FR-022) |
| author_revealed | bool | padrão `false`; vira `true` na 1ª saída de `IN_REVIEW`; **nunca volta** (FR-061) |
| revealed_at | timestamptz, nulo | |
| is_hidden | bool | padrão `false`; moderação (FR-074) |
| vote_count | int | padrão 0; desnormalizado (research R8) |
| vote_sum | int | padrão 0; desnormalizado |
| search_vector | tsvector **gerado** | `setweight(to_tsvector('pt_unaccent', fold_plural(title)),'A') \|\| setweight(to_tsvector('pt_unaccent', fold_plural(description)),'B')`; `fold_plural` troca o final "-ões" por "-ao" (não é função do banco, e sim a expressão `regexp_replace` de research R1); nunca contém dados do autor (research R1) |
| created_at, updated_at | timestamptz | |

**Status** (`IdeaStatus`): `DRAFT` (Rascunho), `IN_REVIEW` (Em avaliação), `REVIEW_CLOSED`
(Avaliação encerrada), `SENT_TO_MANAGEMENT` (Levada à gestão), `PRIORITIZED` (Priorizada),
`IN_EXECUTION` (Em execução), `IMPLEMENTED` (Implantada), `ARCHIVED` (Arquivada).

**Índices**:

- `GIN(search_vector)`: busca por texto (FR-051, SC-009).
- `(status, is_hidden, published_at DESC)`: catálogo por data e filtro por status.
- Expressão `((vote_sum::numeric / NULLIF(vote_count,0)) DESC NULLS LAST, vote_count DESC)`:
  ordenação por avaliação.
- `(author, created_at DESC)`: "minhas ideias" (FR-062).

**Constraints**:

- `CHECK (status = 'DRAFT') = (published_at IS NULL)`.
- `CHECK (NOT author_revealed OR status <> 'DRAFT')`.
- `CHECK (vote_count >= 0 AND vote_sum BETWEEN vote_count AND 5*vote_count)`.

**Regras derivadas** (calculadas, não armazenadas):

- `average = round(vote_sum / vote_count, 1)` ou nulo ("sem avaliações").
- `voting_open = (status == IN_REVIEW)`.
- `discussion_open = status in {IN_REVIEW, REVIEW_CLOSED, SENT_TO_MANAGEMENT, PRIORITIZED}`
  (FR-045).
- `editable = (status == DRAFT)` (FR-019, FR-023).
- `in_catalog = status != DRAFT and not is_hidden` (FR-050).

### Máquina de estados

```text
          AUTHOR                LAB                        LAB
DRAFT ───────────▶ IN_REVIEW ─────────▶ REVIEW_CLOSED ─────────▶ SENT_TO_MANAGEMENT
                       │  LAB (encerra)                 │ LAB          │ LAB
                       └────────────────────────────────┼──────────────┘
                                                        ▼               ▼
                                                    ARCHIVED ◀──── (LAB, de REVIEW_CLOSED
                                                                    ou SENT_TO_MANAGEMENT)
SENT_TO_MANAGEMENT ──LAB──▶ PRIORITIZED ──LAB──▶ IN_EXECUTION ──LAB──▶ IMPLEMENTED

MANAGEMENT: IN_REVIEW | REVIEW_CLOSED | SENT_TO_MANAGEMENT ──▶ PRIORITIZED
```

| De | Para | Papel | Efeitos |
|----|------|-------|---------|
| DRAFT | IN_REVIEW | AUTHOR | `published_at=now`; registra `StatusChange` (não reversível) |
| IN_REVIEW | REVIEW_CLOSED | LAB | revela o autor; e-mail ao autor |
| IN_REVIEW | SENT_TO_MANAGEMENT | LAB | encerra a votação e revela o autor no mesmo ato |
| REVIEW_CLOSED | SENT_TO_MANAGEMENT | LAB | |
| SENT_TO_MANAGEMENT | PRIORITIZED | LAB | |
| PRIORITIZED | IN_EXECUTION | LAB | discussão passa a ser só de leitura |
| IN_EXECUTION | IMPLEMENTED | LAB | |
| REVIEW_CLOSED, SENT_TO_MANAGEMENT | ARCHIVED | LAB | discussão passa a ser só de leitura |
| IN_REVIEW, REVIEW_CLOSED, SENT_TO_MANAGEMENT | PRIORITIZED | MANAGEMENT | revela o autor se vier de IN_REVIEW; e-mail ao autor **e** ao Laboratório |
| *(qualquer, exceto a publicação)* | status anterior | LAB (reversão) | justificativa obrigatória; voltar a IN_REVIEW reabre a votação; o autor continua revelado (FR-088) |

Qualquer par fora da tabela é recusado (FR-071, FR-086). Com `is_hidden=true`, toda mudança de
status, inclusive a reversão, é recusada até a ideia ser restaurada. Um usuário com `is_lab` **e**
`is_management` age como LAB, exceto ao priorizar a partir de IN_REVIEW ou REVIEW_CLOSED, que é
exclusivo de MANAGEMENT. Nesse caso, o papel registrado é o escolhido na ação (a API recebe
`as_role`).

---

## Attachment (`attachments.Attachment`)

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| idea | FK Idea (CASCADE) | só é criado ou removido com a ideia em DRAFT; exceção: exclusão pelo Laboratório no admin (FR-089) |
| storage_key | varchar | `attachments/<uuid4>`, aleatório; sem o nome original |
| original_name | varchar(255) | visível só ao autor e ao Laboratório (FR-029) |
| display_name | varchar(64) | `anexo-<8 hex>.<ext>`; gerado no envio |
| mime_type | varchar(100) | tipo **verificado** pelo conteúdo; lista permitida em research R5 |
| kind | enum `PDF`, `IMAGE`, `VIDEO` | |
| size_bytes | bigint | ≤ limite por tipo |
| metadata_stripped | bool | `true` para PDF e imagem; `false` para vídeo (FR-028) |

`CHECK (metadata_stripped OR kind = 'VIDEO')`: um PDF ou uma imagem só existe no banco depois de
limpo. Se a limpeza falhar, o envio é recusado e nada é gravado (research R13).

Excluir o registro, também em cascata, apaga o objeto do storage depois do commit. Um *job* diário
remove objetos sem registro (FR-021, research R14).

Regra: no máximo `ATTACHMENT_MAX_COUNT` (padrão 5) por ideia, validado no serviço com
`select_for_update` na ideia. Incluir ou remover um anexo incrementa `Idea.content_version`.

---

## AIEvaluation (`ai_evaluation.AIEvaluation`)

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| idea | FK Idea (CASCADE) | |
| status | enum `PENDING`, `RUNNING`, `DONE`, `FAILED` | |
| evaluated_version | int | `Idea.content_version` no momento do pedido |
| cost_score | smallint, nulo | 0–5 (`CHECK`); obrigatório se DONE |
| feasibility_score | smallint, nulo | 0–5 |
| execution_score | smallint, nulo | 0–5 |
| suggestions | text | obrigatório se DONE |
| skipped_attachments | jsonb | lista de `display_name` não considerados |
| model_name | varchar | modelo configurado usado |
| prompt_version | FK PromptVersion (`SET_NULL`), nulo | versão do prompt usada; gravada em cada `PENDING → RUNNING`; nula se nunca começou ou se a versão foi excluída. Só aparece no admin, nunca em `AIEvaluationOut` |
| failure_reason | varchar, nulo | interno; o autor vê só "falhou" |
| attempts | smallint | padrão 0; tentativas do ciclo atual; volta a 0 a cada novo ciclo; não passa de `AI_MAX_ATTEMPTS` |
| timeout_cycles | smallint | padrão 0; ciclos seguidos encerrados por tempo excedido com a IA respondendo a outras ideias |
| queued_at | timestamptz | última entrada na fila, inclusive nova tentativa |
| requested_at, completed_at | timestamptz | |
| started_at | timestamptz, nulo | início da execução atual; nulo em `PENDING` |

**Constraints**:

- Índice único parcial `(idea) WHERE status IN ('PENDING','RUNNING')`: no máximo uma avaliação
  em andamento por ideia (FR-019).
- `CHECK` de que, quando `status='DONE'`, as três notas e as sugestões não são nulas.

**Estados**: `PENDING → RUNNING → DONE | FAILED`. `FAILED` permite um novo pedido, que cria um
novo registro, mesmo com a ideia publicada (FR-027). A avaliação exibida é a mais recente, em
qualquer estado, inclusive `FAILED`.

- **Falha transitória** (IA fora do ar ou lenta): volta de `RUNNING` para `PENDING`, sem limite de
  ciclos, salvo a regra de tempo excedido abaixo.
- **Ciclo**: até `AI_MAX_ATTEMPTS` tentativas seguidas, com *backoff* sempre menor que
  `AI_STALE_MINUTES`. O *job* periódico (a cada minuto, só com `AI_ENABLED=true`) inicia um novo ciclo
  para avaliações `PENDING` com `queued_at` há mais de `AI_STALE_MINUTES`: zera `attempts`, atualiza
  `queued_at` e as põe na fila. A tarefa só começa se o registro estiver `PENDING`, então uma entrada
  repetida na fila não tem efeito.
- **Tempo excedido só com esta ideia** (FR-027): ao esgotar um ciclo, se a última tentativa excedeu o
  tempo e a avaliação de outra ideia ficou `DONE` nos últimos `AI_STALE_MINUTES`, soma 1 a
  `timeout_cycles`. Ao chegar a `AI_MAX_TIMEOUT_CYCLES` (padrão 3), vira `FAILED`. Se a última falha foi
  de outro tipo, `timeout_cycles` volta a 0. Sem outra avaliação `DONE` no período, não muda, porque não
  dá para distinguir da IA fora do ar.
- **Execução interrompida**: `RUNNING` com `started_at` há mais de `AI_STALE_MINUTES` volta a
  `PENDING`, em um novo ciclo, sem mudar `timeout_cycles`. Um resultado só é gravado se o registro ainda estiver `RUNNING` com o mesmo
  `started_at`.
- **Cancelamento** (FR-015): editar título, descrição ou anexos apaga o registro `PENDING` da ideia.
  Ao iniciar, com `select_for_update` na ideia, a tarefa também apaga o registro, sem enviar nada, se
  `evaluated_version != idea.content_version`. O conteúdo a enviar é montado nessa mesma transação.

Se `evaluated_version < idea.content_version`, ela é marcada como "versão anterior" (FR-020).
Pode ser concluída depois da publicação (Edge Case). Com `AI_ENABLED=false`, fica `PENDING` até a IA
ser religada (FR-105).

---

## PromptVersion (`ai_evaluation.PromptVersion`)

A parte editável do prompt da IA. A parte fixa fica no código. As regras completas estão no
[modelo da 003](../003-admin-prompt-ia/data-model.md).

| Campo | Tipo | Regras |
|-------|------|--------|
| number | bigint PK, automático | crescente a partir de 1; nunca reutilizado; pode haver saltos |
| text | text | 1 a 10.000 caracteres, sem contar os espaços das pontas; sem dados de pessoas (a tela lembra, o sistema não verifica) |
| author | FK User (PROTECT), nulo | nulo só na versão 1, a inicial |
| created_at | timestamptz | |
| is_active | bool | no máximo uma linha verdadeira (`UniqueConstraint` condicional) |

- **Imutável**: só `is_active` muda, ao criar outra versão ou reativar uma anterior.
- **Exclusão**: uma por vez, com confirmação, salvo a ativa e a nº 1. As avaliações que a usaram ficam sem
  versão.
- Criar, reativar e excluir geram um `LogEntry`, sem o texto.
- Eliminar os dados do autor (FR-102) mantém a versão, ligada ao cadastro com valores neutros.

---

## Vote (`community.Vote`)

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| idea | FK Idea (CASCADE) | |
| voter | FK User (PROTECT) | |
| stars | smallint | 1–5 (`CHECK`) |
| updated_at | timestamptz | |

- `UNIQUE(idea, voter)` (FR-032).
- Regras no serviço, numa única transação com `select_for_update` na ideia:
  `idea.status == IN_REVIEW` (FR-033); `voter != idea.author` (FR-031); `not voter.is_lab` e, para
  ex-membros, `idea.published_at > data da última saída` (FR-036). A política
  `vote_block_reason` (research R12) reúne essas regras e devolve o primeiro motivo que valer, nesta ordem:
  `VOTING_CLOSED`, `AUTHOR`, `LAB`, `FORMER_LAB`. Depois, *upsert* e ajuste de `vote_sum`/`vote_count`.
- `stars` **nunca é serializado** a ninguém além do próprio votante, para que ele veja o
  próprio voto (FR-035). A única exceção é o admin (FR-007), onde o Laboratório vê e corrige os votos, com
  `vote_sum`/`vote_count` recalculados.

---

## Comment (`community.Comment`)

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| idea | FK Idea (CASCADE) | |
| author | FK User (PROTECT) | nome sempre exibido (FR-041) |
| parent | FK Comment, nulo | resposta; deve ser da mesma ideia |
| text | text | obrigatório; máx. 5.000 caracteres (premissa do plano) |
| is_hidden | bool | moderação |
| created_at | timestamptz | |

- Só é criado se `idea.discussion_open` e `idea.in_catalog`, ou se o usuário for do
  Laboratório e a ideia estiver oculta (FR-045).
- Serialização: nome e data do autor do comentário; **sem** indicador de autoria da ideia
  (FR-042). Comentário oculto é devolvido como
  `{id, hidden: true, replies: [...]}`, sem texto nem autor, exceto para o Laboratório.
- Exibição: árvore com respostas aninhadas a qualquer comentário. A interface indenta até 2
  níveis e mostra "em resposta a <nome>" nos mais profundos.

---

## StatusChange (`ideas.StatusChange`)

Registro de cada transição (FR-073, FR-079, FR-087, FR-088). A aplicação nunca o altera. No
admin, só `justification` pode ser editada, para retirar dados pessoais (FR-102); os demais campos
são somente leitura, sem inclusão nem exclusão.

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| idea | FK Idea (CASCADE) | |
| from_status | enum IdeaStatus | |
| to_status | enum IdeaStatus | |
| actor | FK User (PROTECT) | |
| actor_role | enum `AUTHOR`, `LAB`, `MANAGEMENT` | |
| actor_is_author | bool | `actor == idea.author`; vale para o Laboratório (FR-079) e a Gestão (FR-086) |
| is_revert | bool | |
| reverts | FK StatusChange, nulo, único | a mudança desfeita |
| justification | text, nulo | obrigatória quando `is_revert` (`CHECK`) |
| created_at | timestamptz | |

**Mudança efetiva** = `is_revert=false` e não referenciada por nenhum `reverts`. Desfazer age
sobre a mudança efetiva mais recente. Se ela for `DRAFT→IN_REVIEW`, a ação é recusada.

## ModerationAction (`curation.ModerationAction`)

A aplicação nunca o altera. No admin vale a mesma regra de `StatusChange`: só
`justification` pode ser editada.

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| target_idea | FK Idea, nulo | exatamente um dos dois alvos (`CHECK`) |
| target_comment | FK Comment, nulo | |
| action | enum `HIDE`, `RESTORE` | |
| justification | text, nulo | obrigatória em `HIDE` (`CHECK`, FR-074) |
| actor | FK User (PROTECT) | sempre um humano do Laboratório (FR-076) |
| actor_is_author | bool | autor do conteúdo **ou** da ideia (FR-079) |
| created_at | timestamptz | |

---

## Notification (`notifications.Notification`)

*Outbox* de e-mails (research R3).

| Campo | Tipo | Regras |
|-------|------|--------|
| id | UUID PK | |
| recipient | FK User | |
| reason | enum | `AI_EVALUATION_READY`, `NEW_COMMENT`, `NEW_REPLY`, `STATUS_CHANGED`, `MANAGEMENT_PRIORITIZED` (ao Laboratório), `CONTENT_HIDDEN` |
| idea | FK Idea (CASCADE) | link obrigatório no e-mail (FR-090); excluir um rascunho apaga também seus e-mails, enviados ou não (FR-021) |
| subject | varchar(200) | renderizado no evento, já filtrado pela política de anonimato |
| body_text | text | idem |
| status | enum `PENDING`, `SENT`, `FAILED` | |
| attempts | smallint | máximo configurável (padrão 10) |
| last_error | text, nulo | |
| created_at, sent_at | timestamptz | |

- É criada na mesma transação da ação que a origina.
- **Retenção** (FR-094): um *job* diário apaga o registro inteiro quando
  `coalesce(sent_at, created_at) < agora - EMAIL_RETENTION_DAYS` (padrão 90). Além deste, só
  `AccessRefusal` (FR-103, FR-107) e as sessões expiradas do Django, que guardam o ID token (research R2),
  têm exclusão automática.
- Não se cria notificação para o próprio autor da ação (cenário 5 da US3, FR-043, FR-044) nem para usuário
  com `is_active=false` (FR-090).
- As ações "Eliminar dados pessoais" e "Liberar e-mail" também apagam registros daqui (ver `User`).
- `MANAGEMENT_PRIORITIZED`: uma por membro do Laboratório na hora do evento, exceto quem
  priorizou.
- O catálogo de mensagens e as regras de conteúdo estão em
  [contracts/notifications.md](./contracts/notifications.md).

---

## Alteração no admin (`django.contrib.admin.LogEntry`)

Modelo do próprio Django, sem tabela nova (FR-007, research R11). Registra o que o Laboratório faz no admin,
inclusive criar, reativar e excluir versões do prompt.

| Campo | Regras |
|-------|--------|
| user | quem alterou |
| content_type, object_id, object_repr | o dado alterado; `object_repr` traz só o tipo e o id, nunca nome, e-mail, título ou texto |
| action_flag | inclusão, alteração ou exclusão |
| change_message | nomes dos campos alterados ou da ação executada, nunca os valores |
| action_time | quando |

É somente leitura no admin. A exclusão de `User` é desativada no admin, para não apagar esses
registros em cascata. Como o registro é permanente, o `__str__` de todos os modelos devolve só o tipo e
o id; assim, um dado eliminado a pedido do titular (FR-102) não continua no registro.

`StatusChange`, `ModerationAction` e `RoleGrant` apontam para `User` por chave, sem copiar nome, login ou
e-mail, então a eliminação vale também para eles (FR-103). Um dado pessoal escrito numa justificativa é
corrigido à parte pelo Laboratório, no admin.

Como esses registros não podem ser excluídos, o admin também não exclui ideias publicadas nem
comentários. Para eliminar dados pessoais deles, o Laboratório edita os textos (título, descrição, comentário e
`AIEvaluation.suggestions`) e exclui os anexos (FR-089).

---

## Configuração de busca (migração inicial de `ideas`)

```sql
CREATE EXTENSION IF NOT EXISTS unaccent;          -- extensão "trusted" no PG ≥ 13
CREATE TEXT SEARCH CONFIGURATION pt_unaccent (COPY = portuguese);
ALTER TEXT SEARCH CONFIGURATION pt_unaccent
  ALTER MAPPING FOR hword, hword_part, word WITH unaccent, portuguese_stem;
```

Precisa vir antes da criação da coluna `search_vector`. Detalhes e plano B em research R1.
