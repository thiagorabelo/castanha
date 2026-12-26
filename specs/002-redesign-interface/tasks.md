---
description: "Tarefas de implementação do redesign da interface do Castanha"
---

# Tasks: Redesign da Interface do Castanha

**Input**: documentos de `specs/002-redesign-interface/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/ui.md](./contracts/ui.md), [diferencas.md](./diferencas.md), [quickstart.md](./quickstart.md)

**Tests**: obrigatórios. O Princípio I da constituição exige TDD: em cada etapa, os testes são escritos ou alterados primeiro e DEVEM ser vistos falhar antes da implementação.

**Organization**: as tarefas seguem as 14 etapas do plan.md, de E0 a E13, tela a tela, por decisão do responsável. A história de cada tarefa está no rótulo; a tabela "Etapas por história" mostra o caminho inverso.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode ser feita em paralelo (arquivos diferentes, sem depender de tarefa incompleta do mesmo grupo).
- **[Story]**: história da spec (US1 a US5). E0 e E13 não têm rótulo, porque valem para todas.
- **Numeração**: começa em T301, para não se confundir com T001 a T208 da spec 001, citadas nos commits.
- **D-xx**: diferença de [diferencas.md](./diferencas.md). Os textos exatos estão lá e não são repetidos aqui. **Rxxx**: decisão de [research.md](./research.md).

## Path Conventions

- Tudo em `frontend/`. Testes Vitest ao lado do código (`*.spec.ts`); testes Playwright em `frontend/e2e/`.
- Caminhos `core/`, `shared/` e `features/` são relativos a `frontend/src/app/`.
- "O modelo" é [modelo/modelo-g-caju-pomar.html](./modelo/modelo-g-caju-pomar.html): referência visual, nunca código a copiar.

## Regras de todas as etapas

1. **Nada muda em `backend/` nem em `infra/`**, e nenhum teste do backend muda. Se for preciso, a etapa saiu do escopo: parar e avisar o responsável (FR-202, SC-205).
2. **Um teste atual do frontend só muda se uma diferença decidida o contradiz.** A tarefa e o commit citam o D-xx. Só mudam os testes da tabela "Testes atuais que mudam". Se outro falhar, o defeito está na implementação. Se ele contradisser mesmo uma diferença, acrescentar a linha à tabela antes de mudá-lo. Acrescentar testes ou verificações, como em `e2e/a11y.ts` (T303), e ajustar o tempo limite (T309) não conta como mudar um teste, desde que nenhuma verificação atual seja retirada, trocada ou afrouxada.
3. **Nenhuma dependência nova.** `frontend/package.json` e `frontend/package-lock.json` não mudam. Continuam Angular e Tailwind; a letra é servida pela aplicação.
4. Diferença de comportamento ou de texto que não esteja em `diferencas.md` é acrescentada lá e decidida pelo responsável **antes** de ser implementada (FR-205).
5. Toda tela cumpre as "Regras de toda tela" de [contracts/ui.md](./contracts/ui.md#regras-de-toda-tela). O autor só é escrito a partir do campo `author` da API, também em texto para leitor de tela (FR-228).
6. **Fechamento de cada etapa**: as duas últimas tarefas são sempre estas.
   - **Suítes**: reconstruir as imagens (`docker compose up -d --build frontend` e `docker compose --profile test build frontend-test`) e rodar todas as suítes de [quickstart.md](./quickstart.md#suítes-automáticas): pytest inteiro, Vitest, lint, format:check e E2E com axe. `git diff --stat main -- backend infra` não mostra nada.
   - **Aprovação visual**: só o responsável pode aprová-la. Quem implementa prepara o ambiente, indica as telas, **para e espera a resposta**. Nunca marca essa tarefa por conta própria. A etapa seguinte começa depois da aprovação.

## Testes atuais que mudam

| Etapa | Teste | O que muda | Motivo |
|-------|-------|------------|--------|
| E1 | `app.spec.ts` | "Castanha" sai de `header p` e vai para o link do logotipo; o menu é procurado por `nav[aria-label="Principal"]` | D-01, D-02 |
| E1 | `features/privacy/privacy.spec.ts` | só a preparação: passa a ter `provideRouter([])`, porque o caminho de navegação tem links. Nenhuma verificação muda | D-02 |
| E2 | `features/home/home.spec.ts` | título do Início e texto do botão de entrar | D-08, D-12 |
| E4 | `features/idea/vote-panel/vote-panel.spec.ts`, `e2e/us2-vote.spec.ts` | "avaliações" vira "votos"; some "Ninguém avaliou ainda" | D-22, D-25 |
| E4 | `e2e/us1-idea.spec.ts` | o link de download passa a se chamar "Baixar anexo-…" | D-29 |
| E5 | `features/idea/idea.spec.ts`, `e2e/us1-idea.spec.ts` | a confirmação sai da janela do navegador e vai para a do sistema | D-38 |
| E6 | `shared/us1-components.spec.ts` | "até 5 anexos" vira "Até 5 anexos" na dica (a mensagem de recusa não muda) | D-43 |
| E9 | `features/dashboard/dashboard.spec.ts`, `e2e/us6-dashboard.spec.ts` | linhas da tabela viram itens de lista; ordem e textos do item | D-48, D-51 |
| E10 | `features/roles/roles.spec.ts`, `e2e/us5-curation.spec.ts`, `e2e/a11y.spec.ts` | "catálogo" vira "Castanha" na ajuda; "Conceder Gestão"; "Desativado" | D-55 |
| E11 | `e2e/privacy.spec.ts` | "enquanto o catálogo existir" vira "enquanto o Castanha existir" | D-88 |

A tabela do plan.md tem as mesmas mudanças. `features/access/access.spec.ts` não afirma nenhum texto que muda: só ganha testes novos.

---

## Phase 1: E0 — Base (Setup e Foundational)

**Purpose**: ponto de partida registrado, tema, letra, imagem, classes comuns e verificações automáticas. Bloqueia todas as outras etapas.

**Independent Test**: as telas atuais funcionam como antes, com as cores e a letra novas, e a página não faz pedidos para fora.

### Ponto de partida

- [ ] T301 Antes de qualquer mudança, rodar **todas** as suítes de [quickstart.md](./quickstart.md#suítes-automáticas) e criar `docs/validacao-redesign.md` com a data, o commit, o número de testes de cada suíte, a duração do E2E, o tamanho do build de produção e uma tabela de aprovação com as etapas E0 a E13. Se algo já falhar, parar e avisar o responsável antes de seguir
- [ ] T302 Escrever `docs/adr/0010-interface-propria-com-tailwind.md` (Contexto, Decisão, Consequências, Alternativas): aparência em variáveis do tema do Tailwind, componentes próprios, letra e imagem servidas pela aplicação, ajustes de contraste e nenhuma biblioteca de componentes (R201 a R204, R207, R212); acrescentar a linha à tabela de `docs/adr/README.md` (Princípio VI)

### Testes da E0

- [ ] T303 Ampliar `frontend/e2e/a11y.ts` conforme R210: `expectNoA11yViolations` passa a conferir axe em 1280 e em 320 px, ausência de rolagem horizontal em 320, 640, 768 e 1280 px e área de toque de 44 por 44 px em 320 px (para rádio e caixa escondidos, medir o rótulo; links no meio de texto não contam), devolvendo a largura original no fim. Em endereços `/admin`, só o axe, como hoje. Uma lista `LAYOUT_PENDING`, com a etapa que resolve cada item, identifica a tela por endereço **e estado**: em `/ideias/:id`, ideia publicada (E4), rascunho (E5) e página com a Curadoria ou a Decisão da Gestão (E8) são itens separados, reconhecidos pelo que está na tela. Ela dispensa as telas ainda não refeitas **só** das verificações novas; o axe em 1280 px vale sempre. Rodar e preencher a lista apenas com o que falhar de fato (SC-203, SC-206, FR-224, FR-225)
- [ ] T304 [P] Criar `frontend/e2e/layout.spec.ts` com os testes da base, vistos falhar (o de pedidos externos já passa hoje e protege contra regressões): a letra Nunito carrega do próprio endereço; nenhuma tela pública ou de quem entrou faz pedido a outro endereço além do Castanha (o login no Keycloak fica fora da contagem); com o `.woff2` bloqueado os textos continuam visíveis; os pares de cor da tabela de R203, lidos das variáveis de [contracts/ui.md](./contracts/ui.md#tema), atingem o contraste mínimo, inclusive o anel de foco em cada fundo (FR-206, FR-221, FR-222, SC-207)

### Implementação da E0

- [ ] T305 [P] Acrescentar `frontend/src/fonts/nunito-latin-wght-normal.woff2` (39.896 bytes, de `@fontsource-variable/nunito` 6.0.0, baixado fora do repositório, sem instalar o pacote) e a sua licença em `frontend/public/fonts/OFL.txt` (R201)
- [ ] T306 [P] Converter `specs/002-redesign-interface/modelo/castanha.png` para `frontend/public/images/castanha-v1.webp`, com transparência e cerca de 17 KB, com ferramenta de fora do projeto (R212)
- [ ] T307 Declarar em `frontend/src/styles.css` o `@font-face` da Nunito (`font-display: swap`, `unicode-range` do pacote) e, em `@theme static`, todas as variáveis de [contracts/ui.md](./contracts/ui.md#tema), com os pontos de quebra em `rem` (depende de T305, T304) (R201 a R203)
- [ ] T308 Refazer em `frontend/src/styles.css` a base e as classes comuns, com os mesmos nomes (`.button`, `.button-secondary`, `.link`, `.field`, `.notice`, `.error`), e criar `.wrap` (1160 px), a variação de botão que oculta ou exclui, o anel duplo de foco e a altura mínima de 44 px até 760 px (depende de T307) (R202, FR-203, FR-221, FR-225)
- [ ] T309 Rodar de novo o E2E e retirar de `LAYOUT_PENDING`, em `frontend/e2e/a11y.ts`, o que as classes comuns já resolveram; se algum teste passar do tempo limite só por causa das verificações novas, ajustar `timeout` em `frontend/e2e/playwright.config.ts` com base na duração medida (depende de T303, T308)

### Fechamento da E0

- [ ] T310 Rodar todas as suítes (regra 6) e registrar o resultado e o tamanho do build em `docs/validacao-redesign.md`; os limites de `frontend/angular.json` não mudam e letra e imagem somam menos de 60 KB (depende de T301 a T309)
- [ ] T311 **Aprovação visual do responsável**: cores, letra, botões, campos e avisos nas telas atuais, comparados com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T310)

**Checkpoint**: base pronta. As telas antigas continuam funcionando.

---

## Phase 2: E1 — Cabeçalho, menu, faixa de título, rodapé e avisos gerais (US1) 🎯 MVP

**Goal**: o mesmo topo em todas as telas, com o menu recolhido no celular.

**Independent Test**: quickstart, cenário 1, com cada perfil, em 1280 e 320 px.

**Diferenças**: D-01 a D-05, D-07, D-71 a D-73, D-93; D-88 nos avisos gerais.

### Testes da E1

- [ ] T312 [US1] Ajustar e ampliar `frontend/src/app/app.spec.ts`. Mudam só duas buscas: "Castanha" no link do logotipo que leva a `/` (D-01) e o menu por `nav[aria-label="Principal"]` (D-02). Novos: seção marcada em cada endereço conforme [data-model.md](./data-model.md#seção-do-menu), com `aria-current="page"` na própria tela e `true` nas de dentro da seção (D-03); topo que depende de a pessoa ter entrado, também no Início e no acesso recusado (D-07); botão "Menu" com `aria-expanded` e `aria-controls`, que fecha ao escolher um item, ao ser acionado de novo e com Esc, com o foco de volta nele, e que não existe para quem não entrou (D-05); aviso de fora do ar com "Castanha" (D-88)
- [ ] T313 [P] [US1] Criar `frontend/src/app/shared/page-band/page-band.spec.ts`: um só `<h1>`, que recebe foco por código; `<nav aria-label="Você está em">` sem lista, começando por "Início", com a tela atual sem link e com `aria-current="page"`; ação como conteúdo; título de 150 caracteres sem espaços não é cortado (D-02, FR-208, R204)
- [ ] T314 [P] [US1] Acrescentar a `frontend/src/app/core/core.spec.ts` a mensagem de falha de conexão com "Castanha" no lugar de "catálogo", sem mudar os testes atuais (D-88)
- [ ] T315 [P] [US1] Acrescentar `provideRouter([])` à preparação de `frontend/src/app/features/privacy/privacy.spec.ts`, sem mudar nenhuma verificação (D-02)
- [ ] T316 [P] [US1] Acrescentar a `frontend/src/app/features/idea/idea.spec.ts` a seção do menu e o caminho conforme o status. Enquanto carrega, nenhuma seção marcada, título "Ideia" e caminho "Início / Catálogo / Ideia"; no rascunho, "Minhas ideias" nos dois; na publicada e na não encontrada, "Catálogo" nos dois (D-02, D-03, contracts/ui.md "Topo de cada tela")
- [ ] T317 [US1] Ampliar `frontend/e2e/layout.spec.ts` (depende de T304): cabeçalho e começo da faixa na mesma posição em todas as telas, menos o Início, em 1280 e 320 px (SC-202); um só menu ao alargar a janela com ele aberto; visitante vê "Entrar" sem "Menu" em 320 px; rodapé no fim da janela em telas curtas (FR-211); nome de pessoa longo no cabeçalho quebra de linha, sem sobrepor itens, em 1280 e 320 px, com a resposta de `/api/v1/me` trocada no próprio teste; cada tela abre no alto e "voltar" retoma a posição da lista, mesmo com a lista chegando da API depois da navegação (D-93)
- [ ] T318 [US5] Criar `frontend/e2e/keyboard-mobile.spec.ts`, na largura de 320 px (entrar antes em 1280 px, porque `signIn` espera o link "Sair" à vista): atalho "Pular para o conteúdo" no primeiro Tab, abrir e fechar o menu e navegar só com o teclado, com o foco sempre visível (D-71, FR-226, SC-204)

### Implementação da E1

- [ ] T319 [US1] Criar `frontend/src/app/shared/page-band/page-band.ts`, com altura mínima igual em todas as telas e quebra em qualquer ponto (depende de T313) (R204, contracts/ui.md "Topo de cada tela")
- [ ] T320 [P] [US1] Criar `frontend/src/app/core/navigation.ts`, com o sinal da seção atual, e declarar a seção de cada rota em `data` em `frontend/src/app/app.routes.ts` (depende de T312) (R204, [data-model.md](./data-model.md#seção-do-menu))
- [ ] T321 [US1] Refazer `frontend/src/app/app.html`, `app.ts` e `app.css`: logotipo com a castanha (`alt=""`), menu em um só bloco, botão "Menu" até 760 px, item atual com fundo e sublinhado branco, `<main>` na largura toda, rodapé e aviso de fora do ar; e `scrollbar-gutter: stable` em `frontend/src/styles.css` (depende de T320, T306) (D-01 a D-05, D-07, D-71, D-73, R203 a R205, FR-207, FR-209 a FR-211)
- [ ] T322 [US1] Ativar `scrollPositionRestoration: 'enabled'` em `frontend/src/app/app.config.ts` e fazer o foco no conteúdo, ao trocar de tela, não mover a página, em `frontend/src/app/app.ts`; o atalho continua movendo (depende de T321, T317) (D-93, R211). A opção do Angular pode agir antes de a lista chegar da API: se o teste de "voltar" de T317 falhar por isso, retomar a posição guardada depois que a lista for desenhada, sem dependência nova
- [ ] T323 [US1] Trocar o `<h1>` pela faixa, com caminho, título e ação da tabela de contracts/ui.md, e pôr o conteúdo em `.wrap`, em `frontend/src/app/features/` (`catalog/catalog.ts`, `idea/idea.html` e `idea.ts`, `idea-editor/idea-editor.html`, `my-ideas/my-ideas.ts`, `dashboard/dashboard.ts`, `roles/roles.ts`, `privacy/privacy.html` e `privacy.ts`, `access/access-refused.ts`, `forbidden.ts`, `not-found.ts`, `sign-out.ts`); no Início, só `.wrap`. A página da ideia informa a sua seção depois de carregar (depende de T319, T320, T316, T315) (D-02, D-03, FR-208)
- [ ] T324 [P] [US1] Aplicar o visual novo aos avisos de sessão terminada em `frontend/src/app/shared/session-expired.ts` e `account-notice.ts`, com os mesmos textos e ações, e trocar "catálogo" por "Castanha" na falha de conexão em `frontend/src/app/core/ideas-api.ts` (depende de T314) (D-72, D-73, D-88)
- [ ] T325 [US5] Retirar de `LAYOUT_PENDING`, em `frontend/e2e/a11y.ts`, o que só falhava pelo cabeçalho ou pelo rodapé e conferir o axe com o menu aberto em `frontend/e2e/layout.spec.ts` (depende de T321, T323) (SC-203)

### Fechamento da E1

- [ ] T326 [US1] Rodar todas as suítes (regra 6) e registrar em `docs/validacao-redesign.md` (depende de T312 a T325)
- [ ] T327 [US1] **Aprovação visual do responsável**: topo, menu do celular aberto e fechado, faixa e rodapé em todas as telas, comparados com o modelo em 1280, 768 e 320 px, e quickstart, cenário 1; registrar em `docs/validacao-redesign.md` (depende de T326)

**Checkpoint**: MVP. O Castanha já tem a identidade nova em todas as telas.

---

## Phase 3: E2 — Início (US2)

**Goal**: a abertura do modelo apresenta o Castanha e leva à entrada.

**Independent Test**: abrir `/` e `/?saiu=1` sem sessão e `/` com sessão, em 1280 e 320 px.

**Diferenças**: D-06, D-08 a D-12, D-74.

- [ ] T328 [US2] Ajustar `frontend/src/app/features/home/home.spec.ts`: título "Toda ideia nasce de uma semente" (D-08) e botão "Entrar com a conta institucional" (D-12). Novos: apresentação da D-09, três blocos com os textos da D-10, a frase de quem pode usar sem o título "Quem pode usar" (D-11), "Ver as ideias" para quem entrou (D-74) e nenhuma faixa de título (D-06)
- [ ] T329 [P] [US5] Retirar `/` de `LAYOUT_PENDING` em `frontend/e2e/a11y.ts`, se estiver lá, e acrescentar a `frontend/e2e/keyboard-mobile.spec.ts` a chegada por teclado do Início ao botão de entrar, em 320 px
- [ ] T330 [US2] Refazer `frontend/src/app/features/home/home.ts` com a abertura, a castanha decorativa, o aviso "Você saiu" e os três blocos, e trocar o texto do botão em `frontend/src/app/shared/login-link.ts`, usado também na falha de entrada (depende de T328, T329) (D-06, D-08 a D-12, D-74)
- [ ] T331 [US2] Rodar todas as suítes (regra 6) e registrar em `docs/validacao-redesign.md` (depende de T328 a T330)
- [ ] T332 [US2] **Aprovação visual do responsável**: Início sem sessão, com sessão e depois de sair, comparado com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T331)

---

## Phase 4: E3 — Catálogo (US2)

**Goal**: ideias em cartões, com a mesma busca, filtros, ordem, páginas e endereço de hoje.

**Independent Test**: quickstart, cenário 2, passo 1, e a jornada de `us4-catalog.spec.ts` sem alteração.

**Diferenças**: D-13 a D-20, D-75, D-92.

### Testes da E3

- [ ] T333 [P] [US2] Criar `frontend/src/app/core/format.spec.ts` com a função de votos e contagens: singular, plural e ponto de milhar ("1 voto", "1.202 votos") (D-92, R209, [data-model.md](./data-model.md#nota-e-votos))
- [ ] T334 [P] [US2] Criar `frontend/src/app/shared/status-badge.spec.ts`, `score-badge.spec.ts` e `stars.spec.ts`: status em `<strong>`; selo conforme [data-model.md](./data-model.md#nota-e-votos), com "Nota 4,7 de 5" só para leitor de tela (D-16); estrelas escondidas do leitor de tela, com cheia e vazada de formas diferentes (D-26, FR-223)
- [ ] T335 [P] [US2] Criar `frontend/src/app/shared/idea-card.spec.ts`: um só link, com o título como nome (D-15); sem lista dentro do cartão; autor só quando a API o envia e a opção pede, e nada em texto escondido quando `author` é nulo (D-17, FR-228); "Ocultada pela moderação" (D-18); título de 150 caracteres sem espaços quebra
- [ ] T336 [US2] Ampliar `frontend/src/app/features/catalog/catalog.spec.ts`, sem mudar os testes atuais: texto de exemplo (D-14), cartões, "Nenhuma ideia encontrada." como frase inteira (D-20), "Mostrando … de …" (D-19), "Nenhuma ideia foi publicada ainda." (D-75), contagem com ponto de milhar (D-92) e nenhum pedido à API enquanto se digita (D-13)
- [ ] T337 [US5] Retirar `/ideias` de `LAYOUT_PENDING` em `frontend/e2e/a11y.ts` e acrescentar a `frontend/e2e/keyboard-mobile.spec.ts` buscar, filtrar e abrir um cartão só com o teclado em 320 px

### Implementação da E3

- [ ] T338 [US2] Acrescentar a função de votos e contagens a `frontend/src/app/core/format.ts` (depende de T333) (D-92)
- [ ] T339 [US2] Criar `frontend/src/app/shared/status-badge.ts`, `score-badge.ts` e `stars.ts` (depende de T334, T338) (D-16, D-26, R209)
- [ ] T340 [US2] Criar `frontend/src/app/shared/idea-card.ts`, com o título de nível configurável para não pular níveis e a área do link estendida por CSS (depende de T335, T339) (D-15 a D-18, R209)
- [ ] T341 [US2] Refazer `frontend/src/app/features/catalog/catalog.ts`: quadro de busca sobre a faixa, botão "Buscar" mantido, grade de cartões em lista, páginas com área de toque, espera, erro e vazios (depende de T340, T336, T337) (D-13 a D-20, D-75, D-92, FR-212)

### Fechamento da E3

- [ ] T342 [US2] Rodar todas as suítes (regra 6), com `frontend/e2e/us4-catalog.spec.ts` sem alteração, e registrar em `docs/validacao-redesign.md` (depende de T333 a T341)
- [ ] T343 [US2] **Aprovação visual do responsável**: Catálogo com resultados, vazio, com várias páginas e com as ocultadas (como `lab1`), comparado com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T342)

---

## Phase 5: E4 — Ideia: descrição, votação, anexos e discussão (US2)

**Goal**: ler, votar com um clique, ver anexos e comentar, na disposição do modelo.

**Independent Test**: quickstart, cenário 2, passos 2 a 5.

**Diferenças**: D-21 a D-30, D-33 a D-36, D-62, D-65, D-76, D-77, D-79, D-80, D-90.

**Ordem de leitura**: decidida em R206 e já confirmada. Votação à esquerda no computador; no HTML, a descrição vem antes.

### Testes da E4

- [ ] T344 [P] [US2] Ajustar `frontend/src/app/features/idea/vote-panel/vote-panel.spec.ts`: "votos" no lugar de "avaliações", também no aviso ao leitor de tela (D-22), e sem votos some "Quem avaliou", no lugar de "Ninguém avaliou ainda" (D-25). Novos: nomes recolhidos, que abrem com um clique e com o teclado (D-24); texto do aviso da D-23; "Sua nota: 4 de 5…" (D-76) e os motivos de bloqueio (D-77). O teste "keeps showing the page when the names cannot be loaded" não muda: a falha ao carregar os nomes aparece mesmo com zero votos
- [ ] T345 [P] [US2] Acrescentar a `frontend/src/app/core/format.spec.ts` os tamanhos de [data-model.md](./data-model.md#tamanho-do-anexo-d-30): "822 KB", no mínimo "1 KB", "1,2 MB" e "20 MB" (D-30)
- [ ] T346 [P] [US2] Criar `frontend/src/app/shared/modal/modal.spec.ts`: `role="dialog"`, `aria-modal`, título ligado, foco que entra, fica preso e volta a quem abriu, Esc fecha (R207, FR-218)
- [ ] T347 [P] [US2] Criar `frontend/src/app/features/idea/attachments/attachments.spec.ts` conforme [data-model.md](./data-model.md#janela-de-anexo-d-28-d-90): "Baixar" com o nome do arquivo para leitor de tela (D-29); quadrado de imagem e vídeo como botão, com os nomes da D-90; quadrado do PDF sem ação nem foco, e nunca `iframe`, `embed` ou nova aba; janela na ordem título, "Fechar", conteúdo, "Baixar"; vídeo com controles, sem tocar sozinho e com `preload="metadata"`; evento `error` mostra o aviso da D-90 e mantém "Baixar" (D-28, R208, FR-214)
- [ ] T348 [P] [US2] Ampliar `frontend/src/app/features/idea/comments/comments.spec.ts`, sem mudar os testes atuais: "Responder" antes de "Ocultar comentário" (D-33) e as regras que ficam: dois níveis de recuo (D-34), rótulo sem o nome de quem escreveu um comentário ocultado, também em texto escondido (D-35, FR-228), comentário vazio (D-36), lembrete na resposta do Laboratório (D-79) e texto recusado que continua na tela (D-80); completar só as que ainda não têm teste
- [ ] T349 [US2] Ampliar `frontend/src/app/features/idea/idea.spec.ts`, sem mudar os testes atuais: ordem no HTML descrição, votação, anexos, Decisão da Gestão, Curadoria, IA e discussão (D-21, R206); "O nome do autor fica em sigilo durante a avaliação." só com a ideia em avaliação e `author` nulo (D-62); selo "Ocultada pela moderação" junto do status, além do aviso (D-65)
- [ ] T350 [US2] Ajustar `frontend/e2e/us2-vote.spec.ts` ("3,0 de 5" e "1 voto", D-22), mantendo o limite de 1 segundo, e o nome do link de download em `frontend/e2e/us1-idea.spec.ts` ("Baixar anexo-…", D-29)
- [ ] T351 [US2] Acrescentar a `frontend/e2e/layout.spec.ts`: em 1280 px, a votação na coluna da esquerda, no alto, ao lado da descrição, e o Tab indo do caminho para a votação e dela para os anexos; em 320 px, a votação logo depois da descrição (D-21, FR-213, FR-220); janela de uma imagem PNG aberta, com axe em 1280 e 320 px (SC-203)
- [ ] T352 [US5] Retirar de `LAYOUT_PENDING` o item da ideia publicada, sem Curadoria nem Decisão da Gestão, em `frontend/e2e/a11y.ts`, e acrescentar a `frontend/e2e/keyboard-mobile.spec.ts` votar, abrir e fechar a janela de anexo e comentar só com o teclado em 320 px

### Implementação da E4

- [ ] T353 [P] [US2] Mudar `formatSize` em `frontend/src/app/core/format.ts` (depende de T345) (D-30)
- [ ] T354 [US2] Extrair de `frontend/src/app/shared/confirm-dialog/confirm-dialog.ts` a base das janelas para `frontend/src/app/shared/modal/modal.ts` e fazer a confirmação usá-la, com o visual novo e o mesmo comportamento (depende de T346) (R207, FR-218)
- [ ] T355 [US2] Criar `frontend/src/app/features/idea/attachments/attachments.ts` com as linhas e a janela, usando o mesmo `download_url` e `loading="lazy"` (depende de T347, T354, T353) (D-28 a D-30, D-90, R208)
- [ ] T356 [P] [US2] Refazer `frontend/src/app/features/idea/vote-panel/vote-panel.ts` e levar `frontend/src/app/shared/star-rating/star-rating.ts` às variáveis do tema e a 44 px de toque, com as mesmas entradas, saídas e nomes: `star-rating.spec.ts` não muda (depende de T344, T339) (D-22 a D-27, D-76, D-77)
- [ ] T357 [P] [US2] Refazer `frontend/src/app/features/idea/comments/comments.ts` (depende de T348) (D-33 a D-36, D-79, D-80)
- [ ] T358 [US2] Refazer `frontend/src/app/features/idea/idea.html` e `idea.ts` com a grade de R206 (linhas `auto 1fr`, sem `order` nem elemento acionável na descrição), selos, aviso de sigilo e anexos novos (depende de T355, T356, T357, T349, T350, T351, T352) (D-21, D-62, D-65)

### Fechamento da E4

- [ ] T359 [US2] Rodar todas as suítes (regra 6), com `frontend/e2e/us3-comments.spec.ts` sem alteração, e registrar em `docs/validacao-redesign.md` (depende de T344 a T358)
- [ ] T360 [US2] **Aprovação visual do responsável**: ideia em avaliação e encerrada, com e sem votos, com imagem, vídeo, MOV que o navegador não toque e PDF, janelas de anexo e discussão, como `servidor2` e como autor, comparadas com o modelo em 1280, 768 e 320 px. A ordem de leitura já está decidida (R206) e não volta a ser perguntada. Registrar em `docs/validacao-redesign.md` (depende de T359)

---

## Phase 6: E5 — Rascunho e avaliação da IA (US3)

**Goal**: rever, publicar ou excluir o rascunho com a janela do próprio sistema e ler a orientação da IA.

**Independent Test**: como `servidor1`, abrir um rascunho, pedir a avaliação, publicar um e excluir outro.

**Diferenças**: D-31, D-37, D-38, D-63 (IA), D-78. Depende da E4.

- [ ] T361 [US3] Ajustar em `frontend/src/app/features/idea/idea.spec.ts` só "publishes after the confirmation" e "deletes the draft after the confirmation": a confirmação passa para a janela do sistema, com os títulos e botões da D-38. Novos: desistir não envia nada; erro do servidor aparece dentro da janela; "Próximo passo" logo depois da descrição (D-37, R206); depois de publicar, o foco vai para o título. Para a IA: "Só o autor e o Laboratório veem esta parte." (D-63), sugestões com as quebras de linha da API (D-31), anexos não considerados, provedor externo, pedido cancelado e "Tentar de novo" em ideia publicada (D-78), e notas também em número ao lado da barra (FR-217)
- [ ] T362 [P] [US3] Criar `frontend/src/app/shared/meter.spec.ts`: só o desenho, escondido do leitor de tela, com largura proporcional e vazia quando o máximo é zero (contracts/ui.md)
- [ ] T363 [US3] Trocar em `frontend/e2e/us1-idea.spec.ts` os dois `page.on('dialog')` pela janela do sistema, usada por teclado no primeiro teste (D-38)
- [ ] T364 [US5] Retirar o item do rascunho de `LAYOUT_PENDING` em `frontend/e2e/a11y.ts`, conferir com axe as janelas de publicar e excluir em `frontend/e2e/a11y.spec.ts` e publicar só com o teclado em 320 px em `frontend/e2e/keyboard-mobile.spec.ts`
- [ ] T365 [US3] Criar `frontend/src/app/shared/meter.ts` (depende de T362)
- [ ] T366 [US3] Refazer `frontend/src/app/features/idea/ai-evaluation.ts`, `frontend/src/app/shared/ai-disclaimer.ts` e `ai-provider-notice.ts`, com o aviso de que é só orientação junto das notas (depende de T365, T361) (D-31, D-63, D-78, Princípio II)
- [ ] T367 [US3] Pôr "Próximo passo" na coluna da votação e trocar `window.confirm` pela `ConfirmDialog` em `frontend/src/app/features/idea/idea.html` e `idea.ts` (depende de T361, T363, T364, T366) (D-37, D-38, FR-218)
- [ ] T368 [US3] Rodar todas as suítes (regra 6) e registrar em `docs/validacao-redesign.md` (depende de T361 a T367)
- [ ] T369 [US3] **Aprovação visual do responsável**: rascunho, janelas de publicar e excluir e a avaliação da IA pendente, pronta, desatualizada e com falha, comparados com o modelo em 1280, 768 e 320 px. Para os estados pronta e com falha, ligar a IA local com o `ai-stub` só no `.env`, sem mudar o repositório. Registrar em `docs/validacao-redesign.md` (depende de T368). Depois da aprovação, voltar a `AI_ENABLED=false` e recriar os contêineres, porque o E2E supõe a IA desligada

---

## Phase 7: E6 — Cadastrar ideia e Editar rascunho (US3)

**Goal**: escrever com os avisos à vista e sair sem perder texto por engano.

**Independent Test**: quickstart, cenário 3, passos 1 a 3.

**Diferenças**: D-39 a D-44, D-58 a D-61, D-82, D-83, D-89, D-91, D-94.

- [ ] T370 [P] [US3] Ajustar em `frontend/src/app/shared/us1-components.spec.ts` só a dica dos limites para "Até 5 anexos" (D-43); a mensagem de recusa continua com "até 5 anexos" (D-82). Novo: título "Não inclua dados pessoais" com a frase atual (D-40)
- [ ] T371 [P] [US3] Criar `frontend/src/app/shared/confirm-dialog/confirm-dialog.spec.ts` com o texto opcional do botão de desistir, que sem ele continua "Cancelar" (D-89, R207)
- [ ] T372 [US3] Ampliar `frontend/src/app/features/idea-editor/idea-editor.spec.ts`, sem mudar os testes atuais: os três avisos à vista em "Antes de escrever", inclusive "Salvar não publica" (D-41, D-60); caixa da IA marcada (D-39), com o texto da D-61; dica da D-42; contadores "0 de 150 caracteres" e "0 de 10.000 caracteres" sem `aria-live` (D-58) e o limite na descrição dos dois campos (D-94); aviso de que "Excluir" apaga na hora (D-44, D-91); andamento e ideia já publicada (D-83)
- [ ] T373 [US3] Acrescentar a `frontend/src/app/features/idea-editor/idea-editor.spec.ts` os casos de [data-model.md](./data-model.md#alterações-não-salvas-no-cadastro-d-59): "Cancelar" sai direto sem nada a perder; pergunta com texto diferente do salvo ou arquivo a enviar; "Continuar editando" mantém texto e arquivos; "Descartar" leva a `/minhas-ideias`; depois de salvo o texto e recusado o arquivo, só o arquivo conta; a caixa da IA não conta; não age durante um salvamento (D-59, D-89) (depende de T372)
- [ ] T374 [US5] Retirar `/ideias/nova` e `/ideias/:id/editar` de `LAYOUT_PENDING` em `frontend/e2e/a11y.ts`, conferir com axe a janela do "Cancelar" em `frontend/e2e/a11y.spec.ts` e cadastrar só com o teclado em 320 px em `frontend/e2e/keyboard-mobile.spec.ts`
- [ ] T375 [P] [US3] Acrescentar o texto de desistir a `frontend/src/app/shared/confirm-dialog/confirm-dialog.ts` (depende de T371) (R207)
- [ ] T376 [P] [US3] Refazer `frontend/src/app/shared/file-upload.ts` e `privacy-notice.ts`: área tracejada só visual, limites da configuração, recusas e aviso de metadados do vídeo (depende de T370) (D-40, D-43, D-82)
- [ ] T377 [US3] Refazer `frontend/src/app/features/idea-editor/idea-editor.html` e `idea-editor.ts`: quadro lateral antes do formulário no HTML e na tela, contadores, "Anexos já enviados", caixa da IA e "Cancelar" (depende de T375, T376, T373, T374) (D-39 a D-44, D-58 a D-61, D-83, D-89, D-91, D-94, FR-215)
- [ ] T378 [US3] Rodar todas as suítes (regra 6) e registrar em `docs/validacao-redesign.md` (depende de T370 a T377)
- [ ] T379 [US3] **Aprovação visual do responsável**: cadastro vazio, com erros, com arquivos e com a janela do "Cancelar", e edição de rascunho com anexos, comparados com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T378)

---

## Phase 8: E7 — Minhas ideias (US3)

**Goal**: rascunhos primeiro, publicadas depois, com nota e etapa.

**Independent Test**: quickstart, cenário 3, passos 4 e 5.

**Diferenças**: D-45, D-46, D-66 a D-68, D-84. Depende da E3.

- [ ] T380 [P] [US3] Criar `frontend/src/app/shared/progress-steps.spec.ts` com cada status de [data-model.md](./data-model.md#etapa-do-ciclo-de-vida-d-67-d-68): "Etapa N de 6" em texto e nada para arquivada e rascunho, sem usar lista (D-68)
- [ ] T381 [US3] Ampliar `frontend/src/app/features/my-ideas/my-ideas.spec.ts`, sem mudar os testes atuais: seções "Rascunhos" e "Publicadas", cada uma só quando tem ideias, na ordem da API (D-45, D-84, [data-model.md](./data-model.md#minhas-ideias-d-45-d-84)); sem "Autor" (D-46); aviso e "Continuar editando" que abre a edição, depois do link do título (D-66); nota, votos e etapa (D-67); "Mostrando as N mais recentes, de M." (D-84)
- [ ] T382 [US5] Retirar `/minhas-ideias` de `LAYOUT_PENDING` em `frontend/e2e/a11y.ts` e abrir "Continuar editando" só com o teclado em 320 px em `frontend/e2e/keyboard-mobile.spec.ts`
- [ ] T383 [US3] Criar `frontend/src/app/shared/progress-steps.ts` e a opção de etapa em `frontend/src/app/shared/idea-card.ts` (depende de T380, T340) (D-67, D-68)
- [ ] T384 [US3] Refazer `frontend/src/app/features/my-ideas/my-ideas.ts`, com espera, erro e vazio, e remover `frontend/src/app/shared/idea-list.ts`, que fica sem uso (depende de T383, T381, T382) (D-45, D-46, D-66 a D-68, D-84, FR-216)
- [ ] T385 [US3] Rodar todas as suítes (regra 6) e registrar em `docs/validacao-redesign.md` (depende de T380 a T384)
- [ ] T386 [US3] **Aprovação visual do responsável**: só rascunhos, só publicadas, os dois, nenhuma ideia, arquivada e ocultada, comparados com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T385)

---

## Phase 9: E8 — Curadoria e Decisão da Gestão, na ideia (US4)

**Goal**: as mesmas ações de hoje, em quadros que dizem quem os vê.

**Independent Test**: quickstart, cenário 4, passo 1, e priorizar uma ideia como `gestor1` pela página dela.

**Diferenças**: D-32, D-63 (Curadoria), D-64, D-81. Depende da E4.

- [ ] T387 [P] [US4] Ampliar `frontend/src/app/features/curation/curation.spec.ts`, sem mudar os testes atuais: "Só o Laboratório vê esta parte." (D-63) e "(Laboratório de Inovação, autor da ideia)" no histórico (D-81), se ainda não houver teste
- [ ] T388 [P] [US4] Ampliar `frontend/src/app/features/idea/idea.spec.ts`: quadro "Decisão da Gestão", com "Só a Gestão vê esta parte.", só quando `can_prioritize` (D-64). `prioritize.spec.ts` não muda: a mensagem mantém o título da ideia (D-32)
- [ ] T389 [US5] Retirar de `LAYOUT_PENDING` o item da página com a Curadoria ou a Decisão da Gestão em `frontend/e2e/a11y.ts` e acrescentar a `frontend/e2e/keyboard-mobile.spec.ts` uma mudança de status, com a janela, só com o teclado em 320 px
- [ ] T390 [P] [US4] Refazer `frontend/src/app/features/curation/curation.ts`: quadro, botões com os mesmos nomes, ação de ocultar com a variação própria e histórico (depende de T387, T389) (D-63, D-81)
- [ ] T391 [P] [US4] Criar o quadro da Gestão em `frontend/src/app/features/idea/idea.html` e o visual de `frontend/src/app/features/idea/prioritize.ts` (depende de T388, T389) (D-32, D-64)
- [ ] T392 [US4] Rodar todas as suítes (regra 6), com `frontend/e2e/us5-curation.spec.ts` sem alteração, e registrar em `docs/validacao-redesign.md` (depende de T387 a T391)
- [ ] T393 [US4] **Aprovação visual do responsável**: Curadoria em cada status, com ideia ocultada e as janelas, como `lab1`, e Decisão da Gestão como `gestor1`, comparadas com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T392)

---

## Phase 10: E9 — Painel da Gestão (US4)

**Goal**: números do período, barras por status e ranking em lista.

**Independent Test**: quickstart, cenário 4, passos 2 e 3.

**Diferenças**: D-47 a D-53, D-69, D-85. Usa `meter` (E5) e `score-badge` (E3).

- [ ] T394 [US4] Ajustar `frontend/src/app/features/dashboard/dashboard.spec.ts`: linhas do ranking como itens de `<ol>`, na ordem posição, nota, título, IA e ação (D-48), "Viabilidade" e "Sem avaliação da IA" (D-51). Novos: `role="list"` e numeração que continua na página 2 (R209); barras em `<dl>` com número, conforme [data-model.md](./data-model.md#barra-de-ideias-por-status-d-47-d-69), também com soma zero (D-47); frase da D-69; ponto de milhar (D-53); textos da D-49, D-50 e D-52; "Autor não revelado" quando `author` é nulo (FR-228); páginas, erros das datas e "Nenhuma ideia publicada ainda." (D-85); título de 150 caracteres sem espaços com a quebra em qualquer ponto
- [ ] T395 [US4] Ajustar em `frontend/e2e/us6-dashboard.spec.ts` a busca da linha, de `tbody tr` para o item da lista (D-48), e "Sem avaliação da IA" (D-51)
- [ ] T396 [US5] Retirar `/painel` de `LAYOUT_PENDING` em `frontend/e2e/a11y.ts` e percorrer período e ranking só com o teclado em 320 px, como `lab1`, em `frontend/e2e/keyboard-mobile.spec.ts`; a janela "Priorizar" continua conferida em `us6-dashboard.spec.ts`, porque `gestor1` é compartilhado
- [ ] T397 [US4] Refazer `frontend/src/app/features/dashboard/dashboard.ts`, com a disposição estreita até 900 px (`max-lg:`) (depende de T394, T395, T396, T365, T339) (D-47 a D-53, D-69, D-85, FR-217)
- [ ] T398 [US4] Rodar todas as suítes (regra 6) e registrar em `docs/validacao-redesign.md` (depende de T394 a T397)
- [ ] T399 [US4] **Aprovação visual do responsável**: Painel como `gestor1` e como `lab1`, com a segunda página do ranking e a janela "Priorizar", comparado com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T398)

---

## Phase 11: E10 — Perfis (US4)

**Goal**: incluir e remover pessoas sem rolar a tela para os lados.

**Independent Test**: quickstart, cenário 4, passo 4.

**Diferenças**: D-54, D-55, D-86.

- [ ] T400 [US4] Ajustar `frontend/src/app/features/roles/roles.spec.ts`: "Castanha" na ajuda, "Conceder Gestão a …" e "Desativado" (D-55). Novos: "Incluir pessoas" primeiro e a explicação de cada perfil (D-54); "Já é do Laboratório" e "Já tem o perfil Gestão"; busca vazia continua listando todos (D-55); "Mostrando N de M…" (D-86). Os títulos das janelas não mudam
- [ ] T401 [P] [US4] Ajustar os mesmos textos em `frontend/e2e/us5-curation.spec.ts` e `frontend/e2e/a11y.spec.ts` (D-55)
- [ ] T402 [US5] Retirar `/perfis` de `LAYOUT_PENDING` em `frontend/e2e/a11y.ts` e buscar uma pessoa e abrir e cancelar a janela só com o teclado em 320 px em `frontend/e2e/keyboard-mobile.spec.ts`, sem mudar os perfis de ninguém
- [ ] T403 [US4] Refazer `frontend/src/app/features/roles/roles.ts` (depende de T400, T401, T402) (D-54, D-55, D-86)
- [ ] T404 [US4] Rodar todas as suítes (regra 6) e registrar em `docs/validacao-redesign.md` (depende de T400 a T403)
- [ ] T405 [US4] **Aprovação visual do responsável**: Perfis com busca, sem resultado, pessoa desativada e janelas, comparados com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T404)

---

## Phase 12: E11 — Privacidade (US1)

**Goal**: o mesmo conteúdo, com atalhos para cada parte.

**Independent Test**: abrir `/privacidade` sem entrar e usar cada atalho por teclado.

**Diferenças**: D-70, D-87; D-88 no texto da página.

- [ ] T406 [US1] Ampliar `frontend/src/app/features/privacy/privacy.spec.ts`, sem mudar as verificações atuais: "Nesta página" com um atalho para cada parte, que leva o foco ao título dela sem sair da página, apesar do `<base href="/">` (D-70); "Castanha" onde "catálogo" é o nome do sistema (D-88); aviso de prazos não carregados (D-87)
- [ ] T407 [P] [US1] Trocar em `frontend/e2e/privacy.spec.ts` "enquanto o catálogo existir" por "enquanto o Castanha existir" (D-88)
- [ ] T408 [US5] Retirar `/privacidade` de `LAYOUT_PENDING` em `frontend/e2e/a11y.ts` e usar um atalho só com o teclado em 320 px em `frontend/e2e/keyboard-mobile.spec.ts`
- [ ] T409 [US1] Refazer `frontend/src/app/features/privacy/privacy.html` e `privacy.ts`, com a lateral antes do texto no HTML e na tela; fora a D-88, nenhuma frase muda (depende de T406, T407, T408) (D-70, D-87, D-88)
- [ ] T410 [US1] Rodar todas as suítes (regra 6) e registrar em `docs/validacao-redesign.md` (depende de T406 a T409)
- [ ] T411 [US1] **Aprovação visual do responsável**: Privacidade, com e sem a configuração carregada, e os textos trocados pela D-88, comparados com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T410)

---

## Phase 13: E12 — Sair, Acesso recusado, Página restrita e Página não encontrada (US1)

**Goal**: as telas de aviso com o visual novo e o nome certo do sistema.

**Independent Test**: quickstart, cenário 1, passo 5, com os quatro motivos de recusa.

**Diferenças**: D-56, D-57; D-88 no título da aba do acesso recusado.

- [ ] T412 [US1] Ampliar `frontend/src/app/features/access/access.spec.ts`, sem mudar os testes atuais: "Castanha" no lugar de "catálogo" nos motivos (D-56) e no título da aba (D-88); "Voltar ao catálogo" com aparência de botão, ainda um link para `/ideias` (D-57)
- [ ] T413 [US5] Retirar `/sair`, `/acesso-recusado`, `/sem-permissao` e os endereços desconhecidos de `LAYOUT_PENDING` em `frontend/e2e/a11y.ts` e cancelar a saída só com o teclado em 320 px em `frontend/e2e/keyboard-mobile.spec.ts`
- [ ] T414 [US1] Refazer `sign-out.ts`, `access-refused.ts`, `forbidden.ts` e `not-found.ts` em `frontend/src/app/features/access/` e o título da rota em `frontend/src/app/app.routes.ts` (depende de T412, T413) (D-56, D-57, D-88)
- [ ] T415 [US1] Rodar todas as suítes (regra 6), com `frontend/e2e/access.spec.ts` sem alteração, e registrar em `docs/validacao-redesign.md` (depende de T412 a T414)
- [ ] T416 [US1] **Aprovação visual do responsável**: as quatro telas, com os quatro motivos de recusa, comparadas com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T415)

---

## Phase 14: E13 — Fechamento (Polish)

**Purpose**: retirar o que sobrou do visual antigo, conferir tudo e aprovar a entrega.

- [ ] T417 Remover `LAYOUT_PENDING`, que deve estar vazia, de `frontend/e2e/a11y.ts` e ver o E2E `@a11y` passar em todas as telas e larguras (SC-201, SC-203, SC-206)
- [ ] T418 Retirar de `frontend/src/` os estilos antigos: nenhuma cor em hexadecimal fora do tema, nenhuma cor padrão do Tailwind (`blue-`, `gray-`, `amber-`, `red-`), nenhum `order-`, `*-reverse` ou `tabindex` positivo, nenhum endereço externo, nenhum componente sem uso e nada dos quadros de demonstração ou dos dados de exemplo do modelo (FR-204) (contracts/ui.md, "Regras de toda tela"); conferir com busca no código e repetir o Vitest
- [ ] T419 Conferir na aplicação as 94 linhas de `specs/002-redesign-interface/diferencas.md` e registrar o resultado de cada uma, com o teste ou a tela que a comprova, em `docs/validacao-redesign.md` (depende de T417, T418) (SC-208, FR-205, FR-227)
- [ ] T420 [P] Atualizar `README.md`: link para esta spec, ADR 0010 na linha da interface, letra e imagem servidas pela aplicação com a licença, tema em `frontend/src/styles.css`, o que o E2E agora confere e `docs/validacao-redesign.md` (Princípio VI)
- [ ] T421 [P] Atualizar `CLAUDE.md`: funcionalidade 002 e numeração FR-201, SC-201, R201 e T301; na parte do frontend, tema, faixa de título, `core/navigation.ts`, componentes de `shared/`, regra de cores só por variáveis, ADR 0010 e as verificações de `e2e/a11y.ts`, `layout.spec.ts` e `keyboard-mobile.spec.ts` (Princípio VI)
- [ ] T422 Revisar em todos os arquivos alterados de `frontend/src/app/` os quatro pontos de atenção do plan.md ("Reavaliação pós-design") e registrar em `docs/validacao-redesign.md`: autor só pelo campo `author`, comentário ocultado sem nome, nada acionável na descrição e nenhum caminho novo de entrega de anexo (depende de T418) (Princípios III e V)
- [ ] T423 Medir de novo e registrar em `docs/validacao-redesign.md` os limites da spec 001. Quem implementa mede o voto em até 1 segundo com um clique (SC-002) e a busca, a ordem e o filtro em até 2 segundos, com o acervo criado por `docker compose run --rm backend python manage.py seed_ideas --count 5000` (SC-009). O cadastro (SC-001) é medido em T425. Registrar também o tamanho do build comparado com T301 (depende de T418) (SC-209)
- [ ] T424 Rodar todas as suítes (regra 6) e conferir que `git diff --stat main -- backend infra frontend/package.json frontend/package-lock.json frontend/angular.json` não mostra nada; registrar em `docs/validacao-redesign.md` (depende de T417 a T423) (SC-205)
- [ ] T425 **Conferência humana do responsável**: quickstart, cenários 5 e 6, com teclado, leitor de tela (NVDA ou Orca), ampliação de 200% e tons de cinza em todas as telas; e, com uma pessoa que nunca usou o sistema, cadastrar e publicar em menos de 3 minutos, sem ajuda (SC-001 da spec 001); registrar em `docs/validacao-redesign.md` (depende de T424) (US5, SC-204, SC-209, FR-219)
- [ ] T426 **Aprovação visual final do responsável**: todas as telas de FR-201 comparadas com o modelo em 1280, 768 e 320 px; registrar em `docs/validacao-redesign.md` (depende de T425) (SC-201, SC-210)

---

## Dependencies & Execution Order

### Entre etapas

```text
E0 → E1 ─┬→ E2
         ├→ E3 ─┬→ E4 ─┬→ E5 ─┬→ E6
         │      │      │      └→ E9
         │      │      └→ E8
         │      └→ E7
         ├→ E10
         ├→ E11
         └→ E12          todas → E13
```

- **E0 e E1** bloqueiam todas as outras.
- **E3 antes de E4 e E7**: selo, estrelas e cartão nascem na E3.
- **E4 antes de E5 e E8**: as três usam a página da ideia. A base das janelas também nasce na E4.
- **E5 antes de E6 e E9**: o `meter` nasce na E5, e a E6 altera a mesma `ConfirmDialog` que a E5 passa a usar.
- **E10, E11 e E12** só dependem da E1 e podem trocar de ordem. A E10 fica melhor depois da E4, que dá o visual novo à janela de confirmação.
- A ordem recomendada é a numérica, com uma etapa por vez, porque cada uma espera a aprovação visual.

### Etapas por história

| História | Etapas | Pode ser testada sozinha |
|----------|--------|--------------------------|
| US1 (P1) Topo | E1, E11, E12 | percorrer todas as telas e comparar o topo |
| US2 (P1) Encontrar e avaliar | E2, E3, E4 | do Início ao voto e ao comentário |
| US3 (P2) Cadastrar | E5, E6, E7 | cadastrar, editar, publicar e achar em "Minhas ideias" |
| US4 (P3) Curadoria, painel e perfis | E8, E9, E10 | repetir as ações de `lab1` e `gestor1` |
| US5 (P1) Teclado e leitor de tela | uma tarefa em cada etapa, de E1 a E12, e E13 | `keyboard-mobile.spec.ts` e quickstart, cenário 5 |

### Dentro de cada etapa

1. Testes, vistos falhar.
2. Componentes comuns.
3. Tela.
4. Suítes.
5. Aprovação visual.

### Exemplos de trabalho em paralelo

```text
E0: T305 e T306
E1: T313, T314, T315 e T316; depois T324 junto de T321
E3: T333, T334 e T335
E4: T344, T345, T346, T347 e T348; depois T356 e T357
E6: T370 e T371; depois T375 e T376
E8: T387 e T388; depois T390 e T391
E13: T420 e T421
```

`e2e/a11y.ts`, `layout.spec.ts` e `keyboard-mobile.spec.ts` mudam em quase todas as etapas. Por isso, duas etapas não devem andar ao mesmo tempo.

---

## Implementation Strategy

### MVP First

1. Concluir E0 e E1.
2. **Parar e validar** com o quickstart, cenário 1.
3. Já pode ser integrado: a identidade nova está em todas as telas, e as ainda não refeitas funcionam.

### Incremental Delivery

Uma etapa por vez, de E2 a E12. Cada uma pode ser integrada sozinha depois da aprovação. A E13 fecha a entrega.

---

## Notes

- Fazer commit a cada tarefa ou grupo lógico, com a tarefa (Txxx) e, quando um teste atual muda, o D-xx na mensagem.
- Os testes novos podem falhar no meio da etapa; nenhuma etapa termina com teste falhando.
- Não marcar itens de `checklists/`; eles pertencem a quem revisa.
