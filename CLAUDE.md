# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Castanha, sistema do Cajuína LAB (o Laboratório de Inovação do TRE-PI). Toda ideia nasce de uma
semente: servidores cadastram ideias, a IA orienta (opcional), a comunidade vota e comenta com o
autor anônimo, o Laboratório faz a curadoria e a Gestão prioriza. Use o nome Castanha, não
"catálogo", em textos e mensagens novas.
O [README.md](README.md) tem a visão geral, as variáveis de ambiente e a configuração do OIDC.

## Regras do projeto

A constituição em [.specify/memory/constitution.md](.specify/memory/constitution.md) prevalece
sobre qualquer outra prática. Os pontos que mais afetam o código:

- **TDD é inegociável**: escreva o teste, veja-o falhar, depois implemente. Correção de defeito
  começa por um teste que o reproduz.
- **Anonimato do autor** (Princípio III): durante a avaliação, ninguém além do autor e do
  Laboratório vê quem é o autor, nem a Gestão, nem a TI. Uma vez revelado, fica revelado.
- **IA só orienta**: nunca bloqueia, oculta ou reordena ideias; falha da IA não impede o cadastro.
  A IA recebe só título, descrição e anexos, nada sobre pessoas. Acesso só pelo LiteLLM do TRE
  (nunca defina `OPENAI_API_KEY`; `AGNO_TELEMETRY=false` nunca sai).
- **Anexos não são confiáveis**: tipo validado pelo conteúdo (libmagic), só PDF/imagem/vídeo,
  entregues pelo backend com cabeçalhos seguros, nunca inline executável.
- **Idioma**: interface, mensagens de erro da API e documentação em português do Brasil; nomes e
  comentários do código em inglês.
- Tudo roda em contêineres e é configurado por variáveis de ambiente (alvo futuro: OpenShift);
  nada pode depender do Compose.
- Dependência, serviço ou camada nova precisa de justificativa no plano; decisões de arquitetura
  viram ADR em [docs/adr/](docs/adr/). Mantenha o README atualizado.

Funcionalidades seguem o Spec Kit (skills `speckit-*`): spec → plan → tasks → implement. Cada pasta de
`specs/` tem `spec.md` (FR-xxx e SC-xxx, citados no código), `research.md` (decisões Rxx),
`data-model.md`, `contracts/` e `tasks.md` (Txxx, citados nos commits):

- [specs/001-catalogo-ideias-mvp/](specs/001-catalogo-ideias-mvp/): o sistema e a API. Numeração a
  partir de FR-001, SC-001, R1 e T001.
- [specs/002-redesign-interface/](specs/002-redesign-interface/): a interface.
  Numeração a partir de FR-201, SC-201, R201 e T301; as D-xx são as diferenças decididas em relação ao
  modelo visual (`diferencas.md`). Resultados em
  [docs/validacao-redesign.md](docs/validacao-redesign.md).
- [specs/003-admin-prompt-ia/](specs/003-admin-prompt-ia/): o admin do Laboratório e o prompt da IA
  editável, a funcionalidade atual. Numeração a partir de FR-301, SC-301, R301 e T501. Resultados em
  [docs/validacao-admin-prompt.md](docs/validacao-admin-prompt.md).

## Comandos

Tudo roda pelo Docker Compose (o `.env` vem de `.env.example`):

```bash
docker compose up -d --build
docker compose run --rm backend python manage.py migrate
docker compose run --rm backend python manage.py makemigrations
docker compose run --rm backend python manage.py seed_ideas --count 5000

# Backend (pytest usa --reuse-db; passe --create-db depois de mudar migrations)
docker compose run --rm backend pytest
docker compose run --rm backend pytest tests/unit/test_x.py::test_y
docker compose run --rm backend pytest tests/anonymity        # a suíte inteira, ver abaixo
docker compose run --rm backend ruff check . && docker compose run --rm backend ruff format --check .

# Frontend
docker compose --profile test run --rm frontend-test          # Vitest (ng test)
docker compose --profile test run --rm e2e                    # Playwright + axe; precisa do ambiente no ar
docker compose --profile test run --rm e2e sh -c "npm ci && npx playwright test --config e2e/playwright.config.ts --grep @a11y"
```

`npm run lint` e `npm run format:check` (Prettier) valem para o frontend. Os testes de backend usam
o Silo do Compose de verdade (bucket `castanha-tests`), então o ambiente precisa estar no ar.

Aplicação em http://localhost:8080 (nginx serve o Angular e faz proxy de `/api`, `/oidc`,
`/admin` para o Django). Usuários do Keycloak de dev: `lab1`, `gestor1`, `servidor1`, `servidor2`,
`ti1`, `externo1`, com senha igual ao nome. E-mails no Mailpit (8025).

## Arquitetura

**Backend** (`backend/`): Django 5.2 + Django Ninja, um app por domínio em `backend/apps/`
(accounts, ideas, attachments, ai_evaluation, community, curation, dashboard, notifications).
Cada app segue o mesmo padrão: `api.py` (router Ninja) → `services.py` (regras e escrita) /
`queries.py`, com `schemas.py` para entrada e saída e `policies.py` para permissões.

- [backend/config/api.py](backend/config/api.py) cria a única instância `/api/v1` e registra os
  routers. Autenticação é sessão Django + CSRF (o OIDC só abre a sessão, ADR 0002). Erros de
  domínio são `config.errors.DomainError(status, code, message)` e viram `{"code", "message"}`;
  erros de validação nunca ecoam os valores recebidos.
- **Política de anonimato**: [backend/apps/ideas/policies.py](backend/apps/ideas/policies.py) é o
  único lugar que decide quem vê o quê de uma ideia (`can_see_author`, `can_view_idea`, nome
  original do anexo, avaliação da IA). Todo schema de saída e todo e-mail passa por ela (ADR 0004).
- **Ciclo de vida da ideia**: [backend/apps/ideas/lifecycle.py](backend/apps/ideas/lifecycle.py)
  tem a máquina de estados (`TRANSITIONS` por papel: autor, Laboratório, Gestão), o registro em
  `StatusChange`, a reversão e as notificações. Mudança de status passa sempre por `transition()`.
- **Assíncrono**: Celery com duas filas: `ai` (worker-ai, avaliações) e `celery` (e-mails via
  outbox `Notification`, retenção e recuperação de tarefas paradas, agendadas pelo `beat`).
  Avaliações e e-mails são enfileirados depois do commit.
- **IA**: Agno apontando para o LiteLLM. Em dev, o `infra/ai-stub` responde; marcadores no texto
  da ideia forçam cenários: `[ai:fail]`, `[ai:unavailable]`, `[ai:invalid]`, `[ai:slow]`.
- **Busca**: full-text search nativo do PostgreSQL (`apps/ideas/search.py`, ADR 0001).
- **Prompt da IA**: a parte editável fica no banco, em versões imutáveis (`PromptVersion`, uma só ativa),
  escritas só pelos serviços de `apps/ai_evaluation/services.py`; a parte fixa fica em
  [prompts.py](backend/apps/ai_evaluation/prompts.py) e é enviada sempre. Cada avaliação registra a
  versão usada, que aparece só no admin, nunca na API.
- **Admin**: Django admin em `/admin/` ([backend/config/admin_site.py](backend/config/admin_site.py)), só
  para membros ativos do Laboratório, com auditoria de cada alteração (ADR 0011). O acesso vem do perfil,
  por `can_use_admin` (`apps/accounts/policies.py`), que a API nunca consulta; não há lista na
  configuração. O editor do prompt (EasyMDE e Font Awesome) está no repositório: ver
  [VENDOR.md](backend/apps/ai_evaluation/static/admin/ai_evaluation/VENDOR.md).

**Testes do backend** (`backend/tests/`): `unit`, `integration`, `contract`, `anonymity`,
`performance`, com fixtures em `tests/conftest.py` (`user_client`, `lab_client`, que também abre o admin,
`management_client`, `storage`, `attach`, `keycloak` com provedor OIDC
falso) e factories em `tests/factories.py`.

- `tests/contract/test_openapi.py` compara o OpenAPI gerado com
  `specs/.../contracts/api.md`, transcrito no próprio teste: mudar rota ou campo exige mudar o
  contrato e esse arquivo.
- `tests/anonymity/` procura os dados de um autor "secreto" em corpo e cabeçalhos de cada resposta.
  `test_route_coverage.py` falha se alguma rota do OpenAPI não for exercitada pela suíte; por isso
  ela só vale rodando a pasta inteira. **Rota nova precisa de teste de anonimato.**

**Frontend** (`frontend/src/app/`): Angular 21 standalone + Tailwind, sem biblioteca de componentes
(ADR 0010). `core/` tem os clientes da API (`*-api.ts`, tipos em `api.types.ts`), sessão, guards e
interceptor HTTP; `shared/` tem componentes reutilizáveis; `features/<tela>/` tem uma pasta por tela,
com rotas em `app.routes.ts`. A interface segue o eMAG e o
[contrato da interface](specs/002-redesign-interface/contracts/ui.md).

- **Tema**: cores, letra, cantos e pontos de quebra são variáveis em
  [frontend/src/styles.css](frontend/src/styles.css), com as classes comuns (`.button`, `.field`,
  `.badge`, `.notice`). **Cor só por variável** (`bg-brand`, `text-ink-soft`): nunca em hexadecimal nem
  da paleta do Tailwind (`blue-800`). Letra e imagem são servidas pela aplicação; nenhuma tela faz
  pedido a outro endereço.
- **Topo**: toda tela, menos o Início, começa com `app-page-band` (faixa de título: caminho, o único
  `<h1>` e a ação principal). O item marcado no menu vem de `core/navigation.ts`: a rota informa a seção
  em `data`, e a página da ideia a define depois de carregar.
- **`shared/`**: `page-band`, `modal` (base de `confirm-dialog` e da janela de anexo), `idea-card`,
  `status-badge`, `score-badge`, `stars` (só leitura), `star-rating` (voto), `meter`, `progress-steps`.
  Reutilize-os antes de criar outro.
- **Ordem**: a do HTML é a de leitura e a do foco. Não use `order-*`, `*-reverse` nem `tabindex`
  positivo. O autor só é escrito a partir do campo `author` da API, também em texto para leitor de tela.

**Testes E2E** (`frontend/e2e/`): as jornadas chamam `expectNoA11yViolations`, de `a11y.ts`, em cada
tela: axe em 1280 e 320 px, sem rolagem lateral em 320, 640, 768 e 1280 px e área de toque de 44 px.
`layout.spec.ts` confere letra, contraste do tema, topo igual e pedidos externos;
`keyboard-mobile.spec.ts` percorre as telas só com o teclado em 320 px. **Tela nova entra em
`a11y.spec.ts`.** `us5-curation.spec.ts` e `us6-dashboard.spec.ts` alteram o perfil do mesmo `gestor1`:
se um deles falhar por permissão, repita-o sozinho antes de procurar um defeito.
