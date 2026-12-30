# Implementation Plan: Admin do Laboratório e Prompt da IA Editável

**Branch**: `003-admin-prompt-ia` | **Date**: 2026-12-29 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/003-admin-prompt-ia/spec.md`

## Summary

O Django admin passa a ser do Laboratório, e o prompt da IA passa a ser editado nele, com versões.

- **Acesso**: calculado do perfil, `is_active and is_lab`. A lista da configuração sai (R301).
- **Recuperação**: `LAB_INITIAL_MEMBERS` volta a valer no login quando não há membro ativo, com travas para
  logins simultâneos (R302).
- **Prompt**: a parte editável vai para a tabela `PromptVersion`; a fixa fica no código e é sempre enviada
  (R303, R304). A versão é escolhida quando a avaliação começa (R307).
- **Editor**: EasyMDE 2.21.0, servido pela aplicação e configurado para cumprir FR-314 (R308).
- **Nome e documentação**: "painel de emergência" vira "admin" (R312), e o ADR 0011 substitui o 0006 (R311).

## Technical Context

**Language/Version**: Python 3.14, Django (>= 5.2.8); TypeScript 5.9, Angular 21 LTS

**Primary Dependencies**: as atuais (Django admin, Django Ninja, Agno, Celery). **Duas novas**: EasyMDE
2.21.0 e Font Awesome Free 7.3.1 (os ícones dele), arquivos estáticos guardados no repositório, sem pacote
Python nem npm.

**Storage**: PostgreSQL 18; uma tabela e uma chave estrangeira novas, uma migração

**Testing**: pytest, Vitest, Playwright + axe, pelo Docker Compose

**Target Platform**: contêineres Linux; navegadores atuais

**Project Type**: aplicação web (API Django + SPA Angular)

**Performance Goals**: os atuais. O login só ganha travas para quem está na lista e não tem o perfil.

**Constraints**: nenhum pedido externo na tela do prompt; uso só com teclado; anonimato na API inalterado;
nenhuma restrição nova no admin (FR-326)

**Scale/Scope**: cerca de 2.000 usuários, poucos membros do Laboratório e dezenas de versões do prompt

Não restou nenhum `NEEDS CLARIFICATION`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Verificado contra a constituição **2.0.0**.

| Princípio / Restrição | Como o plano atende | Situação |
|-----------------------|---------------------|----------|
| **I. TDD** | Cada etapa começa pelos testes listados abaixo, vistos falhar. | ✅ |
| **II. A IA apenas orienta** | Um prompt ruim só afeta a avaliação. Notas de 0 a 5 e formato continuam validados no código. | ✅ |
| **III. Avaliação imparcial** | Acesso só pelo perfil Laboratório, sem lista, com registro. A TI deixa de ver o autor. A política da API não muda. | ✅ |
| **IV. Pouco atrito e acessibilidade** | Um campo, com barra de formatação, e um botão de salvar. Cada um está justificado na spec. Teclado, axe, 320 px e campo simples de reserva são testados. | ✅ |
| **V. Segurança e LGPD** | Nada sobre pessoas vai à IA. Uma versão com dados de pessoas pode ser excluída (FR-328). Autor e número da versão não são enviados. Nenhum pedido a terceiros. | ✅ |
| **VI. Simplicidade** | Recursos do próprio admin, sem tela Angular nem template novo para o prompt. As dependências estão justificadas em R308. | ✅ |
| Contêineres e variáveis de ambiente | Uma variável a menos. Nada depende do Compose. | ✅ |
| Idioma | Interface e documentos em pt-BR; código em inglês. | ✅ |

**Gate pré-pesquisa**: aprovado. **Reavaliação pós-design**: aprovado, sem violações.

Pontos de atenção para a revisão de código:

1. `can_use_admin` é a única fonte de acesso ao admin e nunca é consultada pela API.
2. O número da versão do prompt não aparece em nenhum esquema de saída.
3. O registro do admin não guarda o texto do prompt.
4. Quem age pode ser o próprio alvo, com a sessão apagada durante o pedido (R301).

## Etapas e testes que vêm primeiro

Cada etapa termina com todas as suítes passando.

### E1 — Acesso pelo perfil (US1)

| Teste | O que prova |
|-------|-------------|
| `anonymity/test_admin_access.py` | Laboratório entra; envio de formulário já aberto é negado sem salvar; servidor, Gestão e TI recebem 403; perder o perfil ou ser desativado vale no pedido seguinte; variável antiga no ambiente não dá acesso |
| `anonymity/conftest.py` | o caso "emergency" vira "TI sem perfil", que não vê o autor em nenhuma rota |
| `contract/test_openapi.py`, `test_votes_api.py` | `EMERGENCY_ADMIN` some; a TI vota; o Laboratório não vota nem recebe notas individuais |
| `unit/test_vote_policy.py`, `test_author_policy.py`, `test_settings.py` | regras sem a lista |
| `integration/test_admin.py` (renomeado) | proteções de FR-305 com um membro do Laboratório; voto da própria ideia alterado e apagado, com média e registro |
| `integration/test_erase_personal_data.py`, `test_release_email.py` | mesmas ações pelo Laboratório; **o último membro age sobre si mesmo** sem erro |

Nos testes de "último membro ativo", quem usa o admin agora também é membro. Os cenários precisam ser
refeitos com essa pessoa como alvo; trocar só a fixture os faria passar ou falhar pelo motivo errado.

### E2 — Recuperação do Laboratório (US1)

| Teste | O que prova |
|-------|-------------|
| `integration/test_oidc_login.py` | sem membro ativo, o cadastro existente da lista recebe o perfil, com registro sem responsável; com membro ativo, não recebe; desativado continua recusado; só membros inativos conta como vazio |
| idem, `transaction=True`, duas conexões | dois logins ao mesmo tempo, com e-mails que já estavam na lista: os dois entram, sem erro, e só um recebe o perfil. O caso raro em que dois recebem é aceito (R302) e não é testado |

`test_initial_lab_membership_applies_only_on_creation` muda: passa a exigir um membro ativo.

### E3 — Versões do prompt no envio (US2)

| Teste | O que prova |
|-------|-------------|
| `unit/test_prompts.py` (novo) | texto inicial + parte fixa = prompt antigo, caractere a caractere |
| `integration/test_prompt_migration.py` (novo) | versão 1 ativa e sem autor; avaliações concluídas, em andamento e com falha ligadas, pela situação; pendentes, vazias |
| `integration/test_prompt_versions.py` (novo) | numeração, uma só ativa, reativação sem cópia, duas mudanças e duas reativações simultâneas; exclusão recusada para a ativa e a nº 1, número não reutilizado, avaliações mantidas sem versão |
| `integration/test_ai_evaluation.py` | versão gravada ao começar; mudança durante a execução; nova tentativa; retomada |
| `contract/test_ai_payload.py`, `unit/test_ai_client.py` | parte fixa em todo envio, inclusive com prompt hostil; `$$` e `{x}` chegam intactos; nenhum dado do autor da versão |
| `contract/test_ai_evaluation_api.py` | a resposta não traz a versão |

### E4 — Tela do prompt (US2)

| Teste | O que prova |
|-------|-------------|
| `integration/test_prompt_admin.py` (novo) | texto inicial preenchido, parte fixa visível, lembretes, as quatro recusas com texto mantido, `\r\n`, conflito por texto novo e por reativação, segundo salvamento com e sem outra mudança, versão imutável, exclusão com confirmação e sem opção em lote, registro sem o texto |
| `e2e/admin-prompt.spec.ts` (novo) | formatação visível, barra usada só com o teclado, Tab e Shift+Tab, nenhum pedido externo (com imagens e links externos no texto), campo simples com o script bloqueado, edição com o CSS e a fonte bloqueados, 320 px e botões de 44 px, conflito em duas janelas |
| `e2e/a11y.spec.ts` | axe na lista, na edição e numa versão, nos temas claro e escuro |

O teste E2E muda a versão ativa do ambiente comum: roda em série e reativa a versão original no fim.

### E5 — Textos (US3)

`access.spec.ts`, `privacy.spec.ts`, `vote-panel.spec.ts` e o teste do cadastro de ideia primeiro, depois
as telas. `e2e/access.spec.ts` e `e2e/a11y.spec.ts` passam a abrir o admin com `lab1`.

### E6 — Documentação (US4)

Lista de R312, ADR 0011 e a busca do cenário 7 do quickstart. `docs/incidentes.md` separa os passos do
Laboratório (admin) dos passos da TI (configuração, contêineres, registros técnicos) e recebe as
orientações da faixa retirada. Ganha os casos de dados de pessoas no prompt e de Laboratório sem membro
ativo. O README registra as versões do EasyMDE e do Font Awesome e como
atualizá-los.

**Ordem**: E1 → E2; E3 → E4. E3 não depende de E1, mas E4 depende de E1 e E3. E5 depende de E1. E6 fecha.

## Publicação

O Castanha ainda não está em produção. Estes passos valem para qualquer ambiente já instalado:

1. A TI confere se há membro ativo no Laboratório, ou alguém em `LAB_INITIAL_MEMBERS`.
2. A TI para o `worker-ai`, migra e sobe a versão nova (R305). As avaliações na fila esperam; as que estavam
   em andamento são retomadas pela tarefa periódica e usam a versão ativa.
3. A TI retira `EMERGENCY_ADMIN_USERS` da configuração, sem urgência.

A TI perde o acesso ao admin nesse momento.

**Primeira produção**: antes de abrir o sistema, a TI define `LAB_INITIAL_MEMBERS`, e o Laboratório recebe o
guia de incidentes já atualizado. **Volta à versão anterior do sistema**: não é definida, porque não há dados
reais; nesses ambientes, o banco pode ser recriado. Se a produção começar antes da 003, esta seção deve ser
revista.

**Condição para a implantação**: os arquivos estáticos do admin e do editor precisam ser entregues em
produção (spec, Assumptions). Entra na lista de condições da spec 001 em E6.

**Limitação que já existe**: os arquivos estáticos do admin são servidos pelo `runserver` em modo de
desenvolvimento. A forma de servi-los em produção faz parte do deploy, que a constituição manda não detalhar
agora. O editor segue o mesmo caminho dos demais; sem ele, o campo simples funciona, mas FR-313 não é
atendido.

## Project Structure

### Documentation (this feature)

```text
specs/003-admin-prompt-ia/
├── plan.md
├── spec.md
├── research.md          # R301 a R312
├── data-model.md
├── quickstart.md
├── contracts/admin.md
└── tasks.md             # Fase 2 (/speckit-tasks), a partir de T501
```

### Source Code (repository root)

```text
backend/
├── config/{admin_site,apps,settings,urls}.py
├── apps/accounts/{policies,models,services,oidc,admin}.py
├── apps/community/{policies,services,admin}.py
├── apps/ai_evaluation/
│   ├── prompts.py                      # FIXED_PROMPT e build_instructions; sai PROMPT_VERSION
│   ├── models.py                       # PromptVersion; AIEvaluation.prompt_version
│   ├── migrations/0003_*.py            # novo
│   ├── services.py                     # criar, reativar, escolher em start()
│   ├── client.py, tasks.py             # recebem o texto
│   ├── admin.py                        # PromptVersionAdmin
│   └── static/admin/ai_evaluation/     # novo: EasyMDE, Font Awesome, licenças, script e CSS próprios
├── templates/admin/                    # sem a faixa de aviso
└── tests/

frontend/
├── src/app/                            # textos e tipos (R312)
└── e2e/admin-prompt.spec.ts            # novo

docs/adr/0011-admin-do-laboratorio.md   # novo
docs/incidentes.md, README.md, CLAUDE.md, .env.example, specs/001-*, specs/002-*   # atualizados
```

**Structure Decision**: a estrutura atual é mantida. O prompt fica no app `ai_evaluation`, que já é o dono
da avaliação. Nenhum app novo.

## Complexity Tracking

Sem violações. A complexidade extra, o EasyMDE com o Font Awesome, está justificada em R308.
