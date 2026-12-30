---
description: "Tarefas de implementação do admin do Laboratório e do prompt da IA editável"
---

# Tasks: Admin do Laboratório e Prompt da IA Editável

**Input**: documentos de `specs/003-admin-prompt-ia/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/admin.md](./contracts/admin.md), [quickstart.md](./quickstart.md), [checklists/security.md](./checklists/security.md)

**Tests**: obrigatórios. O Princípio I da constituição exige TDD: em cada etapa, os testes vêm primeiro e DEVEM ser vistos falhar pelo motivo certo antes da implementação.

**Organization**: uma fase por história, com as etapas E1 a E6 do plan.md dentro. Não há fase de preparação nem de base: a estrutura atual basta, e o que cada história precisa nasce nela.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode ser feita em paralelo (arquivos diferentes, sem depender de tarefa incompleta do mesmo grupo).
- **[Story]**: história da spec (US1 a US4). A validação final não tem rótulo.
- **Numeração**: começa em T501. T001 a T208 são da spec 001, e T301 a T426, da 002.
- **R3xx**: decisão de [research.md](./research.md). **CHK3xx**: achado de [checklists/security.md](./checklists/security.md). Os textos exatos estão nos documentos e não são repetidos aqui.

## Path Conventions

- Backend em `backend/`, testes em `backend/tests/`. Frontend em `frontend/src/app/`, com o teste Vitest ao lado do código. E2E em `frontend/e2e/`.
- "O contrato" é [contracts/admin.md](./contracts/admin.md).

## Regras de todas as etapas

1. **Ver falhar pelo motivo certo.** Um erro de importação, de fixture ou de digitação não conta. Quando a tarefa testa uma proteção que já existe, o teste falha antes porque o Laboratório ainda recebe `403`; depois, passa sem mudar a proteção.
2. **Nenhuma restrição nova no admin** além de FR-305 e das regras das versões do prompt (FR-326).
3. **A API não ganha nada**: nenhuma rota, e a versão do prompt em nenhum esquema de saída. `can_use_admin` nunca é consultada pela API (plan.md, pontos de atenção 1 e 2).
4. **Arquivos comuns**: `backend/tests/conftest.py`, `backend/tests/anonymity/conftest.py`, `backend/tests/integration/test_admin.py` e `frontend/e2e/a11y.spec.ts` mudam em mais de uma tarefa. Essas tarefas são feitas na ordem, nunca em paralelo.
5. **Verificação de cada etapa** (a última tarefa dela). Reconstruir as imagens, subir o ambiente e rodar tudo, com os comandos do [quickstart](./quickstart.md#testes-automatizados), do `CLAUDE.md` e do [quickstart da 002](../002-redesign-interface/quickstart.md#suítes-automáticas):
   - `pytest` completo e, à parte, `pytest tests/anonymity` (a pasta inteira);
   - `ruff check .` e `ruff format --check .`;
   - `python manage.py makemigrations --check --dry-run`;
   - Vitest, `npm run lint` e `npm run format:check` (Prettier);
   - E2E completo, com axe.

   A etapa só termina com tudo passando. Se algo falhar, a correção é da etapa que quebrou.

## Ajustes trazidos para a etapa que os quebra

O plano deixa estes itens para outra etapa. Eles vêm antes, porque a etapa indicada já os afeta.

| Item | No plano | Aqui | Motivo |
|------|----------|------|--------|
| `frontend/e2e/access.spec.ts` e `a11y.spec.ts` abrem o admin com `ti1` | E5 | E1 (T512) | `ti1` passa a receber `403` |
| `EMERGENCY_ADMIN` em `api.types.ts`, `vote-panel.ts` e `vote-panel.spec.ts` | E5 | E1 (T511, T519) | a API deixa de enviar o valor |
| `vote_block_reason`, erro do voto e acesso ao admin em `specs/001-catalogo-ideias-mvp/contracts/api.md` | E6 | E1 (T521) | `test_openapi.py` e o contrato mudam juntos (regra do `CLAUDE.md`) |
| Chamadas de `client.evaluate` e `build_agent` nos testes atuais | não citado | E3 (T531, T533) | as duas funções ganham um parâmetro |

---

## Phase 1: User Story 1 - O Laboratório usa o admin (Priority: P1) 🎯 MVP

**Goal**: o acesso ao admin vem só do perfil Laboratório, com as proteções atuais, e o Laboratório vazio pode ser recuperado.

**Independent Test**: quickstart, cenários 1, 2 e 3.

### E1 — Acesso pelo perfil

#### Testes da E1

> Escrever primeiro. DEVEM ser vistos falhar porque o Laboratório recebe `403` e a lista ainda dá acesso.

- [ ] T501 [US1] Em `backend/tests/conftest.py`, retirar a fixture `emergency_client` e a linha de `EMERGENCY_ADMIN_USERS` de `_stable_settings`; quem usa o admin passa a ser `lab_client`, que já existe. Ajustar o texto inicial de `backend/tests/support/admin.py` (R312). As tarefas T502 a T510 dependem desta
- [ ] T502 [US1] Em `backend/tests/anonymity/conftest.py`, trocar o caso `emergency` de `outsider` por `it`, uma pessoa da TI sem o perfil, que não vê o autor em nenhuma rota (depende de T501) (US1, cenário 10; SC-302)
- [ ] T503 [US1] Refazer `backend/tests/anonymity/test_admin_access.py` conforme "Acesso a `/admin/`" do contrato (depende de T502) (FR-301, FR-302, FR-309, SC-301):
  - entra: Laboratório, com e sem Gestão; `403`: servidor, Gestão e TI; sem sessão: login institucional, sem formulário de senha;
  - perder o perfil dá `403` no pedido seguinte, e ser desativado leva ao login;
  - **envio de um formulário já aberto**, nos dois casos: abrir a tela de alteração, tirar o acesso, enviar e conferir que nada foi salvo nem registrado (CHK311);
  - `EMERGENCY_ADMIN_USERS` no ambiente não cria configuração, não impede a subida e não dá acesso (`load_settings`, de `tests/support/settings.py`). É o único teste que cita o nome antigo (SC-307);
  - estar em `LAB_INITIAL_MEMBERS` sem ter o perfil não dá acesso;
  - títulos "Admin" e "Admin — Castanha", sem a faixa de aviso; "Sair", troca de senha, sessões fora do admin e CPF e vínculo nunca exibidos continuam como hoje
- [ ] T504 [US1] Renomear com `git mv` `backend/tests/integration/test_emergency_admin.py` para `backend/tests/integration/test_admin.py`, usar `lab_client` e conferir **uma a uma as proteções de FR-305**, acrescentando o que faltar (depende de T501) (FR-303, FR-305, FR-326, SC-303):
  - registro somente leitura e permanente, com tipo, identificador, ação e campos, sem valores (CHK312);
  - usuários sem inclusão nem exclusão, com nome, e-mail, login e identificador não editáveis;
  - perfil só para pessoa ativa, com `RoleGrant`; histórico de perfis e trocas de e-mail somente leitura; recusas de acesso só excluíveis;
  - só a justificativa editável em mudanças de status e moderação; ideias publicadas e comentários sem exclusão;
  - avaliações da IA e e-mails sem inclusão e só com os campos de FR-305 editáveis; anexos só vistos e excluídos;
  - média e contagem recalculadas ao criar, alterar, mover e apagar votos;
  - **novo**: o membro que é autor da ideia altera e apaga um voto dela, com média, contagem e registro certos (US1, cenário 8);
  - `test_email_changes_only_for_it` passa a negar só servidor e Gestão
- [ ] T505 [US1] Em `backend/tests/integration/test_admin.py`, refazer os cenários de **último membro ativo com quem usa o admin como alvo** (`it.user`), sem criar outro membro ativo, e cobrir o membro que age sobre si mesmo (depende de T504) (FR-305, spec "Edge Cases", R301, CHK328):
  - retirar o próprio perfil sendo o último ativo é recusado; um membro inativo não conta;
  - desativar a si mesmo sendo o último é aceito: termina em redirecionamento, a sessão some, e o pedido seguinte leva ao login;
  - retirar o próprio perfil havendo outro membro: o pedido seguinte ao admin dá `403`, e a sessão continua em `/api/v1/me`;
  - em todos, o registro aponta para o cadastro da própria pessoa
- [ ] T506 [P] [US1] Em `backend/tests/integration/test_erase_personal_data.py`, usar `lab_client` e refazer com ele como alvo `test_also_from_the_last_active_lab_member` e `test_the_warning_considers_everyone_selected`. Novo: eliminar os próprios dados termina em redirecionamento, encerra a sessão e deixa o registro ligado ao cadastro com valores neutros. A confirmação cita só `LAB_INITIAL_MEMBERS` e manda pedir a retirada à TI antes; `test_only_who_enters_the_panel` passa a negar só servidor e Gestão (depende de T501) (FR-305, FR-307, R301)
- [ ] T507 [P] [US1] Em `backend/tests/integration/test_release_email.py`, o mesmo: `lab_client`, aviso de último membro com ele como alvo, aviso de lista só com `LAB_INITIAL_MEMBERS` e, novo, liberar o próprio e-mail sem erro, com a sessão encerrada (depende de T501) (FR-305, FR-307, R301)
- [ ] T508 [P] [US1] Em `backend/tests/unit/test_author_policy.py` e `test_vote_policy.py`, trocar os casos da lista por: `can_use_admin` igual a `is_active and is_lab`, também em `is_staff`, `has_perm` e `has_module_perms`; usar o admin não muda a política do autor; ordem dos bloqueios `VOTING_CLOSED`, `AUTHOR`, `LAB`, `FORMER_LAB`; TI sem o perfil pode votar (FR-301, FR-304, data-model.md "Motivos de bloqueio do voto")
- [ ] T509 [P] [US1] Em `backend/tests/unit/test_settings.py`, retirar `EMERGENCY_ADMIN_USERS` de `test_safe_defaults` e de `test_emails_and_domains_are_lowercased`; a prova de que ela não tem efeito fica em T503 (FR-302)
- [ ] T510 [P] [US1] Ajustar os demais testes do backend (depende de T501) (FR-303, FR-304, SC-302):
  - `backend/tests/contract/test_openapi.py`: sai `EMERGENCY_ADMIN`;
  - `backend/tests/contract/test_votes_api.py`: a TI sem o perfil vota, o Laboratório não vota, e ninguém recebe a nota de outra pessoa, nem o Laboratório que é autor;
  - `backend/tests/contract/test_catalog_api.py` e `test_dashboard_api.py`: sai `emergency_client`; a TI sem o perfil não abre o Painel da Gestão;
  - `backend/tests/integration/test_vote_service.py`: sai `emergency_admin_cannot_vote`
- [ ] T511 [P] [US1] Em `frontend/src/app/features/idea/vote-panel/vote-panel.spec.ts`, retirar o caso `EMERGENCY_ADMIN` e conferir que as mensagens de bloqueio são exatamente as quatro que restam (FR-304)
- [ ] T512 [P] [US1] Em `frontend/e2e/access.spec.ts` e `frontend/e2e/a11y.spec.ts`, abrir o admin com `lab1` em vez de `ti1`, renomear os testes e conferir que `ti1` recebe `403`; ajustar o comentário de `frontend/e2e/a11y.ts` (FR-301, FR-308)

#### Implementação da E1

- [ ] T513 [US1] Criar `can_use_admin` em `backend/apps/accounts/policies.py`, no lugar de `has_emergency_access`, e usá-la em `backend/apps/accounts/models.py` (`is_staff`, `has_perm`, `has_module_perms`) e em `has_permission` de `backend/config/admin_site.py`. Fazer no mesmo commit de T515: até lá, `backend/apps/community/policies.py` importa a função retirada e o backend não sobe (depende de T503, T508) (FR-301, R301)
- [ ] T514 [US1] Renomear para `CastanhaAdminSite` e `CastanhaAdminConfig` em `backend/config/admin_site.py`, `backend/config/apps.py`, `backend/config/settings.py` (`INSTALLED_APPS`) e `backend/config/urls.py`, com os títulos novos; retirar a faixa e o CSS dela de `backend/templates/admin/base_site.html` (depende de T513) (FR-308, FR-309, R312)
- [ ] T515 [P] [US1] Retirar `VoteBlock.EMERGENCY_ADMIN` e a sua mensagem de `backend/apps/community/policies.py` e `services.py`, e o nome antigo de `backend/apps/community/admin.py`. No mesmo commit de T513 (depende de T510, T513) (FR-304, R301)
- [ ] T516 [US1] Em `backend/apps/accounts/services.py` e `admin.py`, renomear `set_roles_from_panel` para `set_roles_from_admin`, deixar o aviso de lista só com `LAB_INITIAL_MEMBERS` e corrigir os comentários que citam a TI, também em `models.py`. O aviso de último membro deve mandar incluir outra pessoa **antes** de confirmar, porque depois ninguém entra no admin. Se T505 a T507 mostrarem erro quando a sessão em uso é apagada durante o pedido, corrigir aqui (depende de T505, T506, T507, T513) (FR-305, FR-307, R301, R312)
- [ ] T517 [P] [US1] Atualizar `backend/templates/admin/accounts/user/erase_personal_data.html` e `release_email.html`: só `LAB_INITIAL_MEMBERS`, com o pedido à TI antes de executar; quem reativa é o Laboratório; "no admin" no lugar de "neste painel" (depende de T506, T507) (FR-307, FR-308)
- [ ] T518 [US1] Retirar `EMERGENCY_ADMIN_USERS` de `backend/config/settings.py` (depende de T513, T515, T516) (FR-302)
- [ ] T519 [P] [US1] Retirar `EMERGENCY_ADMIN` de `frontend/src/app/core/api.types.ts` e a mensagem dele de `frontend/src/app/features/idea/vote-panel/vote-panel.ts` (depende de T511) (FR-304)
- [ ] T520 [P] [US1] Trocar o nome antigo nos comentários de `backend/apps/ideas/policies.py`, `backend/apps/ideas/admin.py`, `backend/apps/attachments/admin.py`, `backend/apps/attachments/signals.py` e `infra/nginx/default.conf` (FR-308, R312)
- [ ] T521 [P] [US1] Atualizar `specs/001-catalogo-ideias-mvp/contracts/api.md`: `vote_block_reason`, erros de `PUT /ideas/{id}/vote`, tabela de acesso ao admin e a nota da matriz de visibilidade (contrato, "API `/api/v1`"; FR-324)
- [ ] T522 [US1] **Verificação da E1** (regra 5), com tudo passando (depende de T501 a T521)

**Checkpoint**: a TI não entra mais no admin nem vê o autor. O Laboratório entra.

### E2 — Recuperação do Laboratório

Depende da E1.

#### Testes da E2

> DEVEM ser vistos falhar porque o cadastro existente entra sem receber o perfil.

- [ ] T523 [US1] Em `backend/tests/integration/test_oidc_login.py` (FR-306; US1, cenários 7 e 9):
  - sem membro ativo, a pessoa já cadastrada e da lista recebe o perfil ao entrar, com `RoleGrant` sem responsável, e abre `/admin/`; só membros inativos conta como vazio;
  - com um membro ativo, não recebe: `test_initial_lab_membership_applies_only_on_creation` passa a criar esse membro;
  - cadastro desativado continua recusado, sem perfil nem reativação; quem não está na lista não recebe;
  - vale o e-mail validado neste login, não o que estava guardado
- [ ] T524 [US1] Em `backend/tests/integration/test_oidc_login.py`, **logins simultâneos** com `transaction=True`, duas linhas de execução e uma conexão em cada uma, como em `backend/tests/integration/test_roles.py`: duas pessoas já cadastradas, com e-mails que já estavam na lista, entram ao mesmo tempo; as duas entram sem erro, só uma recebe o perfil e há um só `RoleGrant`. O caso raro em que duas recebem não é testado (depende de T523) (FR-306, R302, CHK316)

#### Implementação da E2

- [ ] T525 [US1] Criar `grant_lab_if_leaderless` em `backend/apps/accounts/services.py`, com os quatro passos de R302 e nessa ordem, e chamá-la em `sign_in`, de `backend/apps/accounts/oidc.py`, dentro da transação e antes de gravar o perfil da pessoa. O usuário devolvido por `sign_in` já traz o perfil recebido. Gravar `RoleGrant.role`, `RoleGrant.action` e `RoleGrant.actor` conforme data-model.md, "User e RoleGrant" (depende de T524) (FR-306)
- [ ] T526 [US1] **Verificação da E2** (regra 5), com tudo passando (depende de T523 a T525)

**Checkpoint**: MVP. A User Story 1 está completa e pode ser demonstrada sozinha.

---

## Phase 2: User Story 2 - O Laboratório ajusta o prompt da IA (Priority: P2)

**Goal**: o prompt é editado no admin, com versões, e cada avaliação registra a que usou.

**Independent Test**: quickstart, cenários 4 e 5.

### E3 — Versões do prompt no envio

Não depende da E1.

#### Testes da E3

> DEVEM ser vistos falhar porque `PromptVersion`, os serviços e a coluna ainda não existem. Depois do modelo e da migração, conferir de novo que cada teste falha pela regra que ele prova.

- [ ] T527 [P] [US2] Criar `backend/tests/unit/test_prompts.py`: com o texto inicial, `build_instructions` devolve o prompt antigo **caractere a caractere**, comparado com uma cópia do `SYSTEM_PROMPT` de hoje escrita no próprio teste; com qualquer texto, a parte fixa vem inteira e por último (FR-316, FR-320, R303)
- [ ] T528 [P] [US2] Criar `backend/tests/integration/test_prompt_migration.py`: voltar a `ai_evaluation/0002`, criar avaliações em cada situação, migrar e conferir a versão 1 ativa e sem autor; concluídas, em andamento e com falha ligadas a ela; pendentes, vazias, inclusive as que já tentaram e esperam nova tentativa. Incluir a **falha por tempo esgotado, que tem `started_at` vazio** (`postpone` o limpa antes de marcar a falha). Provar também que a próxima versão criada depois da migração **não recebe o nº 1**. No fim, deixar o banco na última migração (FR-316, FR-319, SC-305, R305, CHK318)
- [ ] T529 [P] [US2] Criar `backend/tests/integration/test_prompt_versions.py` com os serviços (FR-315, FR-317, FR-328, R304, data-model.md "Operações"):
  - criar desativa a anterior, grava autor e data e não muda as outras versões; no máximo uma ativa, também no banco;
  - o próprio serviço, sem o formulário, normaliza o texto e recusa texto vazio, texto longo demais e falta de autor;
  - reativar troca a ativa sem copiar o texto; reativar a que já está ativa não muda nada;
  - excluir é recusado para a ativa e para a nº 1; nas demais, apaga a linha, e a avaliação que a usou mantém notas e sugestões, **sem versão** (`SET_NULL`);
  - o **número nunca é reutilizado**, nem depois de excluir a última; a sequência do banco não gera de novo o nº 1, nem depois da limpeza de um teste com `transaction=True`;
  - eliminar os dados do autor mantém a versão; `str()` não traz autor nem texto
- [ ] T530 [US2] Em `backend/tests/integration/test_prompt_versions.py`, com `transaction=True` e duas conexões: **duas criações** e **duas reativações simultâneas** são aplicadas uma depois da outra, sem erro, e sobra exatamente uma ativa (depende de T529) (FR-315, spec "Edge Cases", R304, CHK329)
- [ ] T531 [US2] Em `backend/tests/integration/test_ai_evaluation.py`, adaptar as três trocas de `client.evaluate` ao parâmetro novo e cobrir a tabela de R307: a versão é escolhida e gravada em `start()`; mudança durante a execução; nova tentativa e retomada com a versão ativa daquele momento; versão excluída durante a execução; troca que vale sem reinício (FR-318, FR-319, SC-305)
- [ ] T532 [US2] Em `backend/tests/integration/test_ai_evaluation.py`, **prompt ruim**: com uma versão ativa cujo texto tem `[ai:fail]` e outra com `[ai:invalid]`, a avaliação falha, e salvar, publicar e pedir de novo continuam funcionando pela API, com a resposta que o autor já recebe hoje (depende de T531) (FR-327, CHK327)
- [ ] T533 [P] [US2] Em `backend/tests/contract/test_ai_payload.py` e `backend/tests/unit/test_ai_client.py`, passar o texto do prompt a `evaluate` e `build_agent` e provar no pedido recebido pelo `ai-stub`: parte fixa completa em todo envio, inclusive com um prompt que manda obedecer às ideias; `$$` e `{x}` chegam intactos (`resolve_in_context=False`); nenhum dado do autor da versão nem o número dela (FR-320, SC-306, R303; US2, cenário 8)
- [ ] T534 [P] [US2] Em `backend/tests/contract/test_ai_evaluation_api.py`, provar que a resposta não traz a versão, com uma avaliação que a tem. Já passa hoje e protege contra regressão (contrato, "API `/api/v1`")

#### Implementação da E3

- [ ] T535 [US2] Criar `PromptVersion` e acrescentar `AIEvaluation.prompt_version` em `backend/apps/ai_evaluation/models.py` (depende de T528, T529). Restrições em data-model.md, "PromptVersion" e "AIEvaluation": `PromptVersion.number`, `PromptVersion.text`, `PromptVersion.author`, `PromptVersion.created_at`, `PromptVersion.is_active` e `AIEvaluation.prompt_version` (FR-315, FR-319, R304)
- [ ] T536 [US2] Criar `backend/apps/ai_evaluation/migrations/0003_prompt_version.py` na ordem de R305, com o texto inicial escrito nela e volta sem efeito, para o teste poder desfazê-la. Ligar as avaliações pela situação (concluída, em andamento ou com falha), e não por `started_at`. Avançar a sequência se `PromptVersion.number` (data-model.md) for gravado de forma explícita (depende de T535) (FR-316, FR-319)
- [ ] T537 [US2] Em `backend/tests/conftest.py`, criar o **receptor de `post_migrate`** que recria a versão inicial, com o nº 1 explícito e o texto da migração, só quando a tabela existe e está sem ela, e que **ajusta a sequência** para nunca gerar o nº 1 nem voltar atrás (depende de T536) (R305, data-model.md `PromptVersion.number`)
- [ ] T538 [US2] Em `backend/apps/ai_evaluation/prompts.py`, deixar `FIXED_PROMPT` e `build_instructions` e retirar `SYSTEM_PROMPT` e `PROMPT_VERSION`; em `backend/apps/ai_evaluation/client.py`, `build_agent` e `evaluate` recebem o texto, com `resolve_in_context=False` e sem consultar o banco (depende de T527, T533) (FR-320, R303, R306)
- [ ] T539 [US2] Criar em `backend/apps/ai_evaluation/services.py` os serviços de criar, reativar e excluir versões, com a versão 1 travada primeiro (R304). O de criar exige o autor e aplica as regras de `PromptVersion.text` numa função que o formulário de T548 também usa (data-model.md, "Onde cada regra vale"). Só eles mudam `PromptVersion.is_active` (data-model.md, "Operações") (depende de T530, T537) (FR-315, FR-317, FR-328)
- [ ] T540 [US2] Em `start()`, de `backend/apps/ai_evaluation/services.py`, ler a versão ativa, gravá-la em `AIEvaluation.prompt_version` (data-model.md, "AIEvaluation") na mesma transação de `PENDING → RUNNING` e devolver o texto lido; em `backend/apps/ai_evaluation/tasks.py`, passá-lo ao cliente (depende de T531, T532, T538, T539) (FR-318, FR-319, R307)
- [ ] T541 [US2] **Verificação da E3** (regra 5), com tudo passando. Antes: parar o `worker-ai`, migrar e subir de novo (quickstart, "Preparo"), e rodar o primeiro `pytest` com `--create-db`. Repetir o `pytest` com `--reuse-db`, para provar que a versão 1 sobrevive entre execuções (depende de T527 a T540)

**Checkpoint**: a IA recebe o mesmo texto de antes, agora vindo do banco e com a versão registrada.

### E4 — Tela do prompt

Depende da E1 e da E3.

#### Testes da E4

> DEVEM ser vistos falhar porque a tela não existe (`404`). Os do editor, depois, porque só há o campo simples.

- [ ] T542 [P] [US2] Criar `backend/tests/integration/test_prompt_admin.py` com a tela de edição do contrato (FR-313, FR-315, FR-320 a FR-322, R309, R310):
  - texto da ativa já preenchido, lembretes, parte fixa somente leitura e um só botão de envio; sem o perfil Laboratório, `403`;
  - salvar cria uma versão ativa, com autor, sem pedir motivo e sem gerar e-mail;
  - as quatro recusas, na ordem de data-model.md, com a mensagem do contrato, nada gravado e o texto mantido; `\r\n` conta como um caractere, e espaços das pontas são retirados;
  - exatamente 10.000 caracteres e texto igual ao de uma versão antiga são aceitos;
  - conflito por texto novo e por reativação; o segundo salvamento cria a versão; com outra mudança no intervalo, o aviso reaparece
- [ ] T543 [US2] Em `backend/tests/integration/test_prompt_admin.py`, a lista e as versões (depende de T542) (FR-315, FR-317, FR-328, SC-303):
  - ordem, colunas e "Sistema" quando não há autor; versão aberta só para leitura, sem alteração por envio direto;
  - "Reativar versão" com uma, nenhuma, várias e a já ativa;
  - exclusão com confirmação; `403` para a ativa e a nº 1, também por envio direto; nenhuma exclusão em lote na lista nem por envio direto;
  - exclusão recusada pelo banco (`IntegrityError` simulado): volta à lista com a mensagem do contrato, sem excluir nem registrar;
  - criação, reativação e exclusão no registro, com quem e quando, **sem o texto do prompt**
- [ ] T544 [US2] Em `backend/tests/integration/test_admin.py`, a lista de avaliações mostra a **situação e a versão**, com "—" quando não há, e o detalhe mostra a versão só para leitura; mudar a situação à mão continua possível sem versão; `PromptVersion` entra em `test_every_model_is_in_the_panel` (FR-319, FR-326, FR-327; US2, cenário 7)
- [ ] T545 [P] [US2] Criar `frontend/e2e/admin-prompt.spec.ts`, em série e com `lab1`. No fim, mesmo com falha, reativa a versão original e exclui as que criou. Testes do uso (FR-313, FR-314, contrato "Editor"):
  - título, lista e negrito aparecem formatados;
  - só com o **teclado**: Tab passa pelos oito botões, entra no campo e sai dele, Shift+Tab volta, e Enter aciona o botão;
  - nome da barra, de cada botão e do campo para leitor de tela;
  - em **320 px**, campo e barra sem rolagem lateral e botões de ao menos 44 × 44 px;
  - conflito em duas janelas, com o texto mantido (quickstart, cenário 5)
- [ ] T546 [US2] Em `frontend/e2e/admin-prompt.spec.ts`, rede e **falhas parciais** (depende de T545) (FR-314, SC-308, CHK325):
  - **nenhum pedido externo** em toda a tela, também com imagens e links externos no texto;
  - com o **script** bloqueado, o campo simples aparece, é editado e salva;
  - com o **estilo** bloqueado e, à parte, com a **fonte de ícones** bloqueada, os botões mantêm nome e função, e o texto é editado e salvo;
  - se a criação do editor falhar no meio, o campo original volta
- [ ] T547 [P] [US2] Em `frontend/e2e/a11y.spec.ts`, acrescentar ao teste do admin a lista de versões, a edição e uma versão aberta, com axe nos temas **claro e escuro** e com um endereço no texto, por causa da cor de `.cm-url` (FR-314, R308)

#### Implementação da E4

- [ ] T548 [US2] Criar em `backend/apps/ai_evaluation/admin.py` o formulário e a tela de edição de `PromptVersionAdmin`, com o campo oculto `base` e a trava desde `clean()` até gravar. O formulário aplica as regras de `PromptVersion.text` (data-model.md), com a função de T539, na ordem de "Recusas ao criar", e a criação passa pelo serviço de T539. Sem template novo, e o campo sem `required` nem `maxlength` (depende de T542) (FR-313, FR-315, FR-320 a FR-322, R309, R310)
- [ ] T549 [US2] Em `backend/apps/ai_evaluation/admin.py`, a lista, a versão somente leitura, a ação "Reativar versão" com `log_change`, a exclusão de uma por vez pelo serviço de T539, com a recusa do banco capturada em volta de `delete_view` (R304), e a retirada de `delete_selected` (depende de T543, T548) (FR-317, FR-328, R309)
- [ ] T550 [US2] Em `backend/apps/ai_evaluation/admin.py`, acrescentar `AIEvaluation.prompt_version` (data-model.md, "AIEvaluation") à lista e ao detalhe de `AIEvaluationAdmin`, somente leitura (depende de T544, T549) (FR-319, FR-327)
- [ ] T551 [P] [US2] Guardar o editor em `backend/apps/ai_evaluation/static/admin/ai_evaluation/` (FR-314, R308):
  - baixar **EasyMDE 2.21.0** e **Font Awesome Free 7.3.1**, das versões publicadas pelos autores, numa pasta temporária fora do repositório e sem instalar pacote;
  - conferir o **SHA-256** dos cinco arquivos com os de R308 **antes** de copiar. Se algum for diferente, parar e avisar o responsável;
  - copiar só esses cinco, com as pastas `css/` e `webfonts/` do Font Awesome, as **licenças** dos dois pacotes e um arquivo com versão, origem e SHA-256
- [ ] T552 [US2] Criar `backend/apps/ai_evaluation/static/admin/ai_evaluation/prompt-editor.js` com toda a "Configuração obrigatória" de R308 e carregá-lo, com os arquivos de T551, só na tela de edição, pelo `Media` do formulário em `backend/apps/ai_evaluation/admin.py` (depende de T545, T546, T550, T551) (FR-313, FR-314, SC-308)
- [ ] T553 [US2] Criar `backend/apps/ai_evaluation/static/admin/ai_evaluation/prompt-editor.css`: cores pelas variáveis do admin nos dois temas, inclusive `.cm-url`, botões de 44 × 44 px e barra que quebra de linha (depende de T547, T552) (FR-314, R308)
- [ ] T554 [US2] **Verificação da E4** (regra 5), com tudo passando. Conferir que a versão ativa do ambiente é a mesma de antes do E2E (depende de T542 a T553)

**Checkpoint**: a User Story 2 está completa. O Laboratório muda o prompt sem a TI.

---

## Phase 3: User Story 3 - As pessoas recebem a orientação certa (Priority: P3)

**Goal**: as telas mandam procurar quem resolve, e a página de privacidade diz quem vê o quê.

**Independent Test**: quickstart, cenário 6.

### E5 — Textos

Depende da E1. Os textos estão no contrato, "Textos do frontend".

#### Testes da E5

> DEVEM ser vistos falhar porque as telas ainda citam a TI e o nome antigo.

- [ ] T555 [P] [US3] Em `frontend/src/app/features/access/access.spec.ts`: `cadastro` e `desativado` citam o "Laboratório de Inovação Cajuína LAB", sem a TI, sem e-mail e sem telefone; `falha` e motivo desconhecido continuam mandando tentar de novo ou procurar a TI; nenhum motivo menciona o admin (FR-310, FR-312)
- [ ] T556 [P] [US3] Em `frontend/src/app/features/privacy/privacy.spec.ts`, um teste para **cada linha de privacidade do contrato**: "Como você entra", "Quais dados são tratados", "Quem vê cada dado", "Prazos" e "Seus direitos"; e a página não cita a TI (FR-311, CHK307, CHK320, CHK321)
- [ ] T557 [P] [US3] Em `frontend/src/app/features/idea-editor/idea-editor.spec.ts`: durante a votação, só o Laboratório vê o autor; o texto não cita a TI nem o admin (FR-310)
- [ ] T558 [P] [US3] Em `frontend/e2e/privacy.spec.ts`, trocar "Laboratório de Inovação e a TI" pelo texto novo e conferir que o admin é citado aqui e não nas outras telas públicas (Início, `/sair` e `/acesso-recusado` em cada motivo) (FR-310, FR-311)

#### Implementação da E5

- [ ] T559 [P] [US3] Atualizar as telas de acesso recusado em `frontend/src/app/features/access/access-refused.ts` (depende de T555) (FR-312)
- [ ] T560 [P] [US3] Atualizar a tela de cadastro de ideia em `frontend/src/app/features/idea-editor/idea-editor.html` (depende de T557) (FR-310)
- [ ] T561 [P] [US3] Atualizar a página de privacidade em `frontend/src/app/features/privacy/privacy.html`, com **todas as linhas de privacidade do contrato**: recusas de acesso, trocas de e-mail e desativação de acessos com o Laboratório; registro de quem criou, reativou ou excluiu uma versão do prompt, com finalidade e quem vê; uma só exceção ao anonimato, com os votos e as notas no admin; prazos sem mudança; o encarregado decide, e o Laboratório executa (depende de T556, T558) (FR-303, FR-307, FR-311)
- [ ] T562 [P] [US3] Trocar o nome antigo nos comentários de `frontend/src/app/core/browser-navigation.ts` e `frontend/src/app/features/access/sign-out.ts` e conferir, com uma busca em `frontend/src/app/`, que só a página de privacidade menciona o admin às pessoas (FR-308, FR-310)
- [ ] T563 [US3] **Verificação da E5** (regra 5), com tudo passando (depende de T555 a T562)

**Checkpoint**: a User Story 3 está completa. Nenhuma tela manda procurar quem não pode resolver.

---

## Phase 4: User Story 4 - A documentação descreve o sistema atual (Priority: P4)

**Goal**: uma descrição única e correta de quem usa o admin, de como tratar incidentes e de como testar um prompt.

**Independent Test**: quickstart, cenários 7 e 8.

### E6 — Documentação

Vem por último, depois de E2, E4 e E5. Documento não tem teste automático: as duas buscas do quickstart, cenário 7, são a conferência. Rodá-las antes de começar e ver que ainda apontam os documentos abaixo. O histórico listado em R312 não muda.

- [ ] T564 [P] [US4] Criar `docs/adr/0011-admin-do-laboratorio.md` com o conteúdo de R311, inclusive as proteções de FR-305 repetidas no texto (FR-325)
- [ ] T565 [US4] Em `docs/adr/0006-painel-de-emergencia.md`, mudar **só a linha da situação**, para apontar o 0011; em `docs/adr/README.md`, acrescentar a linha do 0011 e atualizar a situação do 0006 (depende de T564) (FR-325)
- [ ] T566 [P] [US4] Reescrever `docs/incidentes.md` (FR-307, FR-309, FR-324, SC-309, CHK301, CHK315, CHK330):
  - **separar os passos do Laboratório** (admin) **dos da TI** (configuração, contêineres, registros técnicos), com o responsável indicado em cada passo; retirar um e-mail de `LAB_INITIAL_MEMBERS` é pedido à TI antes;
  - trazer as orientações da faixa retirada e as dos procedimentos que passaram ao Laboratório;
  - caso novo, **dados de pessoas no prompt**: ativar outra versão, excluir a que tem os dados e seguir o procedimento de dados enviados à IA;
  - caso novo, **Laboratório sem membro ativo**: quem percebe, o que a TI faz com a lista e a necessidade de sair e entrar de novo;
  - a seção de acesso pela lista antiga sai
- [ ] T567 [P] [US4] Atualizar `specs/001-catalogo-ideias-mvp/spec.md` (FR-324, CHK306, CHK333):
  - os requisitos e os trechos fora dos requisitos listados em FR-324, com uma sessão nova e datada de "Clarifications"; as sessões antigas não mudam;
  - em "Condições para a implantação", a **entrega dos arquivos estáticos do admin e do editor** em produção, sem detalhar o deploy
- [ ] T568 [P] [US4] Rever `specs/001-catalogo-ideias-mvp/contracts/api.md`, já alterado em T521: retirar o que restar do nome antigo e da TI como quem usa o admin (FR-324)
- [ ] T569 [P] [US4] Atualizar `specs/001-catalogo-ideias-mvp/contracts/notifications.md`: alterações no admin, inclusive no prompt, não geram e-mails (FR-315, FR-324)
- [ ] T570 [P] [US4] Atualizar `specs/001-catalogo-ideias-mvp/contracts/ai-evaluation.md`: mensagem de sistema em duas partes, a editável no banco e a fixa no código (FR-320, FR-324)
- [ ] T571 [P] [US4] Atualizar `specs/001-catalogo-ideias-mvp/data-model.md`: acesso calculado do perfil, motivos de bloqueio do voto, `PromptVersion`, `AIEvaluation.prompt_version`, a entidade "Alteração no admin" e "no painel" trocado por "no admin" (FR-324)
- [ ] T572 [P] [US4] Atualizar `specs/001-catalogo-ideias-mvp/quickstart.md`: usuários de desenvolvimento, voto da TI, cenário 9 com `lab1`, condições de "Keycloak de produção" e, no cenário 10, o **teste de um prompt novo fora da produção**, conforme "Testar um prompt novo antes da produção" do [quickstart](./quickstart.md) (FR-323, FR-324, CHK335)
- [ ] T573 [P] [US4] Atualizar em `specs/002-redesign-interface/spec.md` a linha do que fica de fora (FR-324)
- [ ] T574 [P] [US4] Atualizar `README.md`: acesso ao admin, tabela de variáveis, link para o ADR 0011 e para esta spec, versões do EasyMDE e do Font Awesome, com a licença, e o passo a passo para **conferir avisos de segurança antes de cada publicação** e trocar os arquivos (FR-324, R308, CHK334)
- [ ] T575 [P] [US4] Atualizar `CLAUDE.md`: acesso pelo perfil, `lab_client` no lugar da fixture retirada, prompt versionado e parte fixa, funcionalidade 003 com a sua numeração e o ADR 0011 (FR-324)
- [ ] T576 [P] [US4] Retirar `EMERGENCY_ADMIN_USERS` de `.env.example` e explicar as duas situações em que `LAB_INITIAL_MEMBERS` vale (FR-302, FR-306, FR-324)
- [ ] T577 [US4] **Verificação da E6** (regra 5), com tudo passando, e as duas buscas do quickstart, cenário 7, só com as exceções previstas (depende de T564 a T576) (SC-307)

**Checkpoint**: as quatro histórias estão completas.

---

## Phase 5: Validação

**Purpose**: provar os critérios de sucesso e registrar o resultado. Depende de T577.

- [ ] T578 Preencher em `docs/validacao-admin-prompt.md`, já criado com todos os resultados pendentes, a data, o commit e o resultado de cada suíte, e conferir que a **tabela de medição** de SC-301 a SC-309 continua igual à de [quickstart.md](./quickstart.md#como-cada-critério-de-sucesso-é-medido)
- [ ] T579 Executar o quickstart, cenários 1, 2 e 3, e registrar em `docs/validacao-admin-prompt.md`; no fim, `lab1` ativo e a configuração original de volta (depende de T578) (SC-301, SC-302, SC-303, FR-303, FR-306)
- [ ] T580 Executar o quickstart, cenários 4 (menos o passo 8) e 5, com `AI_ENABLED=true` e o `ai-stub`, e registrar em `docs/validacao-admin-prompt.md`; no fim, a nº 1 ativa e a IA como estava (depende de T579) (SC-303, SC-305, SC-306, SC-308, FR-321, FR-328)
- [ ] T581 Executar o quickstart, cenários 6 e 7 (**as duas buscas pelo nome antigo**), e registrar em `docs/validacao-admin-prompt.md` cada ocorrência que restar e a exceção que a permite (depende de T580) (SC-307, FR-308, FR-310)
- [ ] T582 Rever os quatro pontos de atenção do plan.md em `backend/apps/` e `backend/config/`, e os itens de revisão da constituição, e registrar em `docs/validacao-admin-prompt.md` (depende de T581) (Princípios III, IV e V)
- [ ] T583 **Manual, feita por uma pessoa**: alguém do Laboratório que não participou do desenvolvimento muda o prompt e reativa a versão anterior, com o tempo marcado (quickstart, cenário 4, passo 8): menos de 2 minutos cada, sem a TI. Quem implementa prepara o ambiente, **para e espera**; registrar em `docs/validacao-admin-prompt.md` (depende de T582) (SC-304)
- [ ] T584 **Manual, feita por uma pessoa**: como `lab1` e com dados fictícios, seguir cada procedimento de `docs/incidentes.md` do começo ao fim (quickstart, cenário 8). Quem implementa **para e espera**; registrar em `docs/validacao-admin-prompt.md` (depende de T582) (SC-309)
- [ ] T585 Rodar a verificação da regra 5 pela última vez e completar a tabela de medição em `docs/validacao-admin-prompt.md` (depende de T578 a T584) (SC-301 a SC-309)

---

## Dependencies & Execution Order

### Entre etapas

```text
E1 ─┬→ E2 ───────┐
    ├→ E5 ───────┤
    └─┐          ├→ E6 → Validação
      ├→ E4 ─────┤
E3 ───┘          │
```

- **E1 → E2**: a recuperação termina abrindo o admin pelo perfil.
- **E1 e E3 → E4**: a tela precisa do acesso e do modelo.
- **E1 → E5**: os textos descrevem o acesso novo.
- **E6 por último**: descreve o sistema pronto.
- E3 não depende da E1, mas as duas mudam `backend/tests/conftest.py` (T501 e T537). Se andarem juntas, fazer T501 antes.
- Ordem recomendada: a numérica.

### Etapas por história

| História | Etapas | Pode ser testada sozinha |
|----------|--------|--------------------------|
| US1 (P1) 🎯 MVP | E1, E2 | quickstart, cenários 1 a 3 |
| US2 (P2) | E3, E4 | quickstart, cenários 4 e 5; precisa da E1 |
| US3 (P3) | E5 | quickstart, cenário 6; precisa da E1 |
| US4 (P4) | E6 | quickstart, cenários 7 e 8; precisa das demais |

### Dentro de cada etapa

1. Testes, vistos falhar pelo motivo certo.
2. Modelo e migração, quando houver.
3. Serviços.
4. Admin ou tela.
5. Verificação.

### Exemplos de trabalho em paralelo

```text
US1, E1: T506, T507, T508, T509, T510, T511 e T512, depois de T501
US1, E1: T517, depois de T513 e T515, que vão no mesmo commit; T519, T520 e T521 a qualquer momento depois dos testes
US2, E3: T527, T528, T529, T533 e T534
US2, E4: T542, T545 e T547; depois T548 junto de T551
US3, E5: T555, T556, T557 e T558; depois T559, T560, T561 e T562
US4, E6: T564 e T566 a T576
```

A E2 não tem tarefas em paralelo: os dois testes ficam no mesmo arquivo.

---

## Implementation Strategy

### MVP First

1. Concluir E1 e E2 (T501 a T526).
2. **Parar e validar** com o quickstart, cenários 1 a 3.
3. O sistema já cumpre a constituição 2.0.0: a TI não vê o autor. Até a E5, as telas ainda citam a TI. Por isso, o MVP serve para demonstração, não para abrir o sistema às pessoas.

### Incremental Delivery

E3 e E4 entregam o prompt editável. E5 corrige os textos, E6 fecha a documentação, e a validação prova os critérios. Cada etapa pode ser integrada sozinha depois da sua verificação.

---

## Cobertura dos requisitos

| Requisito | Tarefas |
|-----------|---------|
| FR-301 | T503, T508, T512, T513 |
| FR-302 | T503, T509, T518, T576 |
| FR-303 | T504, T510, T561, T579 |
| FR-304 | T508, T510, T511, T515, T519 |
| FR-305 | T504, T505, T506, T507, T516, T564 |
| FR-306 | T523, T524, T525, T576, T579 |
| FR-307 | T506, T507, T516, T517, T561, T566 |
| FR-308 | T512, T514, T517, T520, T562, T581 |
| FR-309 | T503, T514, T566 |
| FR-310 | T555, T557, T558, T560, T562, T581 |
| FR-311 | T556, T558, T561 |
| FR-312 | T555, T559 |
| FR-313 | T542, T545, T548, T552 |
| FR-314 | T545, T546, T547, T551, T552, T553 |
| FR-315 | T529, T530, T535, T539, T542, T543, T548, T569 |
| FR-316 | T527, T528, T536 |
| FR-317 | T529, T539, T543, T549 |
| FR-318 | T531, T540 |
| FR-319 | T528, T531, T535, T536, T540, T544, T550 |
| FR-320 | T527, T533, T538, T542, T548, T570 |
| FR-321 | T542, T548, T580 |
| FR-322 | T542, T548 |
| FR-323 | T572 |
| FR-324 | T521, T566, T567, T568, T569, T570, T571, T572, T573, T574, T575, T576 |
| FR-325 | T564, T565 |
| FR-326 | T504, T544 |
| FR-327 | T532, T544, T550 |
| FR-328 | T529, T539, T543, T549, T580 |
| SC-301 | T503, T579, T578, T585 |
| SC-302 | T502, T510, T579, T578, T585 |
| SC-303 | T504, T543, T579, T580, T578, T585 |
| SC-304 | T583 (manual), T578, T585 |
| SC-305 | T528, T531, T580, T578, T585 |
| SC-306 | T533, T580, T578, T585 |
| SC-307 | T503, T577, T581, T578, T585 |
| SC-308 | T546, T552, T580, T578, T585 |
| SC-309 | T566, T584 (manual), T578, T585 |

---

## Notes

- Fazer commit a cada tarefa ou grupo lógico, com a tarefa (Txxx) na mensagem.
- Os testes novos podem falhar no meio da etapa; nenhuma etapa termina com teste falhando.
- Não marcar itens de `checklists/`; eles pertencem a quem revisa.
- O Castanha não está em produção: não há tarefa de volta à versão anterior nem de aviso a votantes. Se a produção começar antes, rever a spec, "Ainda sem produção".
