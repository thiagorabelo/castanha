# Validação do redesign da interface

**Roteiro**: [quickstart.md](../specs/002-redesign-interface/quickstart.md) · **Etapas**:
[plan.md](../specs/002-redesign-interface/plan.md#etapas-de-entrega) · **Ambiente**: Docker Compose
local.

## Aprovação por etapa

A aprovação visual é sempre do responsável pelo produto, com a tela ao lado do modelo em 1280, 768 e
320 px (SC-210).

| Etapa | Tela ou parte | Suítes | Aprovação visual |
|-------|---------------|--------|------------------|
| E0 | Base: tema, letra, imagem, classes comuns e verificações | passaram em 2026-12-27 | aprovada pelo responsável em 2026-12-27 |
| E1 | Cabeçalho, menu, faixa de título, rodapé e avisos gerais | passaram em 2026-12-28 | aprovada pelo responsável em 2026-12-28 |
| E2 | Início | passaram em 2026-12-28 | aprovada pelo responsável em 2026-12-28 |
| E3 | Catálogo | passaram em 2026-12-28 | aprovada pelo responsável em 2026-12-28 |
| E4 | Ideia: descrição, votação, anexos e discussão | passaram em 2026-12-28 | aprovada pelo responsável em 2026-12-28 |
| E5 | Rascunho e avaliação da IA | passaram em 2026-12-28 | aprovada pelo responsável em 2026-12-28 |
| E6 | Cadastrar ideia e Editar rascunho | passaram em 2026-12-28 | aprovada pelo responsável em 2026-12-28 |
| E7 | Minhas ideias | passaram em 2026-12-28 | aprovada pelo responsável em 2026-12-28 |
| E8 | Curadoria e Decisão da Gestão | passaram em 2026-12-28 | aprovada pelo responsável em 2026-12-28 |
| E9 | Painel da Gestão | passaram em 2026-12-29 | aprovada pelo responsável em 2026-12-29 |
| E10 | Perfis | passaram em 2026-12-29 | aprovada pelo responsável em 2026-12-29 |
| E11 | Privacidade | passaram em 2026-12-29 | aprovada pelo responsável em 2026-12-29 |
| E12 | Sair, Acesso recusado, Página restrita e Página não encontrada | passaram em 2026-12-29 | aprovada pelo responsável em 2026-12-29 |
| E13 | Fechamento | passaram em 2026-12-29 | aprovada pelo responsável em 2026-12-29 |

## Ponto de partida (T301)

**Data**: 2026-12-27 · **Commit**: `d9a4186`, antes de qualquer mudança no frontend.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram: 1363 e, à parte, os 9 de desempenho |
| Vitest | 181 passaram (17 arquivos) |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 24 passaram em 1 min 30 s, com 2 processos |

Build de produção:

| Arquivo | Tamanho | Transferência estimada |
|---------|--------:|-----------------------:|
| `main` | 356,90 kB | 93,55 kB |
| `styles` | 18,91 kB | 3,90 kB |
| **Total inicial** | **375,81 kB** | **97,44 kB** |

## E0 — Base (T310)

**Data**: 2026-12-27 · sobre o commit `d9a4186`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram: 1363, em dois grupos com bancos separados, e os 9 de desempenho |
| Vitest | 181 passaram (17 arquivos) |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 28 passaram em 1 min 54 s, com 2 processos; 4 são novos, em `layout.spec.ts` |

- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Nenhum teste anterior mudou. O teste mais longo do E2E foi de 18 s para 27 s com as verificações
  novas, perto do limite de 30 s. O limite passou a 60 s.

| Tamanho | Antes | Depois |
|---------|------:|-------:|
| `main` | 356,90 kB | 356,90 kB |
| `styles` | 18,91 kB | 20,76 kB |
| Total inicial | 375,81 kB | 377,66 kB |
| Transferência estimada | 97,44 kB | 98,14 kB |

A letra (39.896 bytes) e a imagem (17.038 bytes) somam 56.934 bytes, abaixo dos 60 KB. Os limites de
`frontend/angular.json` não mudaram.

O que as telas atuais ainda não cumprem está em `LAYOUT_PENDING`, em `frontend/e2e/a11y.ts`, com a etapa
que resolve cada item:

| Tela | Falta | Etapa |
|------|-------|-------|
| Todas | área de toque de "Entrar", "Sair" e do menu | E1 (resolvido) |
| Catálogo | área de toque da caixa e das páginas | E3 (resolvido) |
| Ideia publicada | área de toque das estrelas e de "Voltar ao catálogo" | E4 (resolvido) |
| Cadastrar ideia e Editar rascunho | área de toque da caixa da IA | E6 (resolvido) |
| Painel da Gestão | rolagem lateral em 320 px | E9 (resolvido) |
| Página restrita e Página não encontrada | área de toque de "Voltar ao catálogo" | E12 (resolvido) |

## E1 — Topo, rodapé e avisos gerais (T326)

**Data**: 2026-12-28 · sobre o commit `dd010dd`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram |
| Vitest | 213 passaram (18 arquivos); eram 181 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 37 passaram em 2,3 min, com 2 processos; 9 são novos, em `layout.spec.ts` e `keyboard-mobile.spec.ts` |

- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Dos testes anteriores, mudaram só `app.spec.ts` e `privacy.spec.ts`, como previsto na tabela do
  `tasks.md`.
- A opção de rolagem do Angular age antes de a lista chegar da API: sozinha, "voltar" parava no alto. A
  retomada depois que a lista é desenhada está em `core/scroll-restoration.ts` (T322).
- `LAYOUT_PENDING` não dispensa mais nenhuma tela por causa do cabeçalho ou do rodapé.

| Tamanho | E0 | E1 |
|---------|---:|---:|
| `main` | 356,90 kB | 366,09 kB |
| `styles` | 20,76 kB | 22,74 kB |
| Total inicial | 377,66 kB | 388,83 kB |
| Transferência estimada | 98,14 kB | 100,74 kB |

## E2 — Início (T331)

**Data**: 2026-12-28 · sobre o commit `892d807`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram: 1363, em grupos com bancos separados, e os 9 de desempenho |
| Vitest | 216 passaram (18 arquivos); eram 213 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 38 passaram em 2,1 min, com 3 processos; 1 é novo, em `keyboard-mobile.spec.ts` |

- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Dos testes anteriores, mudou só `home.spec.ts`, como previsto na tabela do `tasks.md`.
- O Início não estava em `LAYOUT_PENDING`; a lista não mudou.

| Tamanho | E1 | E2 |
|---------|---:|---:|
| `main` | 366,09 kB | 366,84 kB |
| `styles` | 22,74 kB | 23,97 kB |
| Total inicial | 388,83 kB | 390,81 kB |
| Transferência estimada | 100,74 kB | 101,28 kB |

## E3 — Catálogo (T342)

**Data**: 2026-12-28 · sobre o commit `d817249`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram: 1363, em dois grupos com bancos separados, e os 9 de desempenho |
| Vitest | 254 passaram (23 arquivos); eram 216 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 40 passaram em 2,4 min, com 2 processos; 2 são novos, em `layout.spec.ts` e `keyboard-mobile.spec.ts` |

- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Nenhum teste anterior mudou, inclusive `us4-catalog.spec.ts`: só houve acréscimos.
- O Catálogo saiu de `LAYOUT_PENDING`.

| Tamanho | E2 | E3 |
|---------|---:|---:|
| `main` | 366,84 kB | 371,69 kB |
| `styles` | 23,97 kB | 28,78 kB |
| Total inicial | 390,81 kB | 400,47 kB |
| Transferência estimada | 101,28 kB | 103,21 kB |

## E4 — Ideia: descrição, votação, anexos e discussão (T359)

**Data**: 2026-12-28 · sobre o commit `8bb57b5`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram: 1363, em dois grupos com bancos separados, e os 9 de desempenho |
| Vitest | 282 passaram (25 arquivos); eram 254 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 44 passaram, em duas partes simultâneas de 2,3 min, com 2 processos cada; 4 são novos, em `layout.spec.ts` e `keyboard-mobile.spec.ts` |

- No E2E, 2 dos 44 testes falharam na primeira execução com `ENOENT`, porque as duas partes usavam a
  mesma pasta `test-results`. Repetidos sozinhos, passaram.
- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Dos testes anteriores, mudaram só `vote-panel.spec.ts`, `us2-vote.spec.ts` e `us1-idea.spec.ts`, como
  previsto na tabela do `tasks.md`. `us3-comments.spec.ts` e `star-rating.spec.ts` não mudaram.
- A ideia publicada saiu de `LAYOUT_PENDING`.
- O rascunho continua em uma coluna, com "Próximo passo" no fim, até a E5 (D-37).

| Tamanho | E3 | E4 |
|---------|---:|---:|
| `main` | 371,69 kB | 378,73 kB |
| `styles` | 28,78 kB | 30,13 kB |
| Total inicial | 400,47 kB | 408,86 kB |
| Transferência estimada | 103,21 kB | 104,73 kB |

## E5 — Rascunho e avaliação da IA (T368)

**Data**: 2026-12-28 · sobre o commit `ae2f963`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram: 1363, em dois grupos com bancos separados, e os 9 de desempenho |
| Vitest | 299 passaram (26 arquivos); eram 282 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 45 passaram: 44 em 3,0 min, com 4 processos, e 1 repetido sozinho; 1 é novo, em `keyboard-mobile.spec.ts` |

- No E2E, "the Laboratório grants Management…" (`us5-curation.spec.ts`) falhou na execução com 4
  processos, porque `us6-dashboard.spec.ts` deu o perfil Gestão ao mesmo `gestor1` ao mesmo tempo.
  Repetido sozinho, passou. Os dois arquivos não devem rodar juntos.
- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Dos testes anteriores, mudaram só `idea.spec.ts` e `us1-idea.spec.ts`, como previsto na tabela do
  `tasks.md`. Em `idea.spec.ts` foram três, e não dois: "a draft belongs to "Minhas ideias"…" também
  publicava pela janela do navegador (D-38).
- O rascunho já não estava em `LAYOUT_PENDING`; a lista não mudou.
- Com a IA ligada no `ai-stub`, axe e rolagem lateral foram conferidos em 1280, 768 e 320 px com a
  avaliação ausente, pendente, pronta, desatualizada e com falha, e nas duas janelas: nenhum problema.

| Tamanho | E4 | E5 |
|---------|---:|---:|
| `main` | 378,73 kB | 380,64 kB |
| `styles` | 30,13 kB | 30,39 kB |
| Total inicial | 408,86 kB | 411,02 kB |
| Transferência estimada | 104,73 kB | 105,16 kB |

## E6 — Cadastrar ideia e Editar rascunho (T378)

**Data**: 2026-12-28 · sobre o commit `ac71828`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram |
| Vitest | 325 passaram (27 arquivos); eram 299 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 46 passaram em 2,7 min, com 2 processos; 1 é novo, em `keyboard-mobile.spec.ts` |

- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Dos testes anteriores, mudou só `us1-components.spec.ts`, como previsto na tabela do `tasks.md`.
- Cadastrar ideia e Editar rascunho saíram de `LAYOUT_PENDING`.
- O teste por teclado em 320 px mostrou o anel de foco cortado quando o Tab rola a página até um
  elemento na borda da janela. Uma margem de rolagem em `styles.css` resolve em todas as telas.

| Tamanho | E5 | E6 |
|---------|---:|---:|
| `main` | 380,64 kB | 385,03 kB |
| `styles` | 30,39 kB | 31,69 kB |
| Total inicial | 411,02 kB | 416,71 kB |
| Transferência estimada | 105,16 kB | 106,13 kB |

## E7 — Minhas ideias (T385)

**Data**: 2026-12-28 · sobre o commit `a92c432`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram: 1363, em dois grupos com bancos separados, e os 9 de desempenho |
| Vitest | 343 passaram (28 arquivos); eram 325 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 47 passaram, em duas partes simultâneas de até 2,6 min, com 2 processos cada; 1 é novo, em `keyboard-mobile.spec.ts` |

- No E2E, o teste novo falhou na primeira execução: ele não previa o espaço que o navegador põe antes
  dos dois-pontos no nome de "Continuar editando". Corrigido o teste, `keyboard-mobile.spec.ts` e
  `layout.spec.ts` foram repetidos inteiros e passaram.
- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Nenhum teste anterior mudou: só houve acréscimos.
- "Minhas ideias" não estava em `LAYOUT_PENDING`; a lista não mudou.
- O modelo não mostra o status nos rascunhos. O selo "Rascunho" continua, porque a tela atual já o
  escreve e um teste atual o exige.
- Com respostas simuladas da API, axe, rolagem lateral e área de toque foram conferidos com só
  rascunhos, só publicadas (com arquivada e ocultada), os dois, nenhuma ideia, lista limitada, títulos
  de 150 letras sem espaço e erro: nenhum problema.

| Tamanho | E6 | E7 |
|---------|---:|---:|
| `main` | 385,03 kB | 387,31 kB |
| `styles` | 31,69 kB | 32,12 kB |
| Total inicial | 416,71 kB | 419,43 kB |
| Transferência estimada | 106,13 kB | 106,72 kB |

## E8 — Curadoria e Decisão da Gestão (T392)

**Data**: 2026-12-28 · sobre o commit `cc976b2`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram: 1363, em dois grupos com bancos separados, e os 9 de desempenho |
| Vitest | 351 passaram (28 arquivos); eram 343 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 48 passaram: 47 em duas partes simultâneas de até 2,4 min, com 2 processos cada, e `us6-dashboard.spec.ts` depois, sozinho; 1 é novo, em `keyboard-mobile.spec.ts` |

- As suítes foram repetidas inteiras depois da D-95 e da D-96; os números são os da segunda execução.
- No backend, os testes que usam anexos precisam ficar no mesmo grupo: o bucket de testes é um só, e cada
  um deles o esvazia. Na primeira execução, com eles nos dois grupos, 3 falharam por isso.
- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Nenhum teste anterior mudou, nem `us5-curation.spec.ts`: só houve acréscimos.
- A Curadoria já não estava em `LAYOUT_PENDING`; a lista não mudou.
- O teste por teclado mostrou um defeito que já existia: depois de mudar o status, o foco se perdia em
  vez de ir para o título "Curadoria". Corrigido. Só o teste no navegador o reproduz; o teste unitário
  acrescentado passa também sem a correção.
- `styles.css` ganhou `.button-brand`, o botão verde cheio do modelo, que o Painel e Perfis também usam.
- "Priorizar" passou a ser o botão principal (laranja), também no Painel, que usa o mesmo componente.
- "Arquivar" passou a vir depois da ação que leva a ideia adiante (D-95), e a data do histórico, depois
  da mudança (D-96). As duas diferenças foram encontradas nesta etapa e decididas pelo responsável.
- Com respostas simuladas da API, axe, rolagem lateral e área de toque foram conferidos em 1280, 768 e
  320 px em cada status, com ideia ocultada e com a Decisão da Gestão, e em 1280 e 320 px em três das
  janelas: nenhum problema.

| Tamanho | E7 | E8 |
|---------|---:|---:|
| `main` | 387,31 kB | 388,18 kB |
| `styles` | 32,12 kB | 32,56 kB |
| Total inicial | 419,43 kB | 420,74 kB |
| Transferência estimada | 106,72 kB | 106,92 kB |

## E9 — Painel da Gestão (T398)

**Data**: 2026-12-29 · sobre o commit `3e3b52b`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram: 1363, em dois grupos com bancos separados, e os 9 de desempenho |
| Vitest | 361 passaram (28 arquivos); eram 351 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 49 passaram: 48 em duas partes simultâneas de até 2,4 min, com 2 processos cada, e `us6-dashboard.spec.ts` depois; 1 é novo, em `keyboard-mobile.spec.ts` |

- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Dos testes anteriores, mudaram só `dashboard.spec.ts` e `us6-dashboard.spec.ts`, como previsto na
  tabela do `tasks.md`.
- O Painel saiu de `LAYOUT_PENDING`. Restam só as duas telas da E12.
- Nos números do período, o nome vem acima do número, e não abaixo como no modelo: a ordem visual tem de
  ser a de leitura (FR-220), e o nome vem antes do valor numa lista de definições.
- Em telas de até 480 px, a barra de cada status fica abaixo do nome e do número, para não ficar curta
  demais.
- Para o Laboratório, que não prioriza, o ranking não reserva a coluna do botão.
- Com respostas simuladas da API, axe, rolagem lateral e área de toque foram conferidos como `gestor1` e
  como `lab1`, com todos os status, números com milhar, título de 150 letras sem espaço, ideia sem votos
  e sem avaliação da IA, e com a janela "Priorizar": nenhum problema.

| Tamanho | E8 | E9 |
|---------|---:|---:|
| `main` | 388,18 kB | 390,29 kB |
| `styles` | 32,56 kB | 35,01 kB |
| Total inicial | 420,74 kB | 425,30 kB |
| Transferência estimada | 106,92 kB | 107,68 kB |

## E10 — Perfis (T404)

**Data**: 2026-12-29 · sobre o commit `fce7794`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram |
| Vitest | 366 passaram (28 arquivos); eram 361 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 50 passaram, um deles só na repetição (ver abaixo): 49 em duas partes simultâneas, com 2 processos cada, e `us6-dashboard.spec.ts` depois; 1 é novo, em `keyboard-mobile.spec.ts` |

- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Na primeira execução do E2E, "the author's screens, with their errors", de `a11y.spec.ts`, passou do
  limite de 60 s, sem nenhuma verificação recusada. O arquivo inteiro foi repetido sem a outra parte ao
  mesmo tempo: 6 passaram, e esse teste levou 30 s. A causa provável é a carga da máquina.
- Dos testes anteriores, mudaram só `roles.spec.ts`, `us5-curation.spec.ts` e `a11y.spec.ts`, como
  previsto na tabela do `tasks.md`.
- Perfis já não estava em `LAYOUT_PENDING`; a lista não mudou.
- Depois de conceder ou remover um perfil, o foco se perdia, porque o botão acionado some. Agora vai para
  o título do quadro em que o botão estava.
- A região que anuncia os resultados da busca passou a existir desde a abertura da tela, para que o
  leitor de tela anuncie também a primeira busca.
- Com respostas simuladas da API, axe, rolagem lateral e área de toque foram conferidos com busca, sem
  resultado e com a janela "Incluir no Laboratório", com pessoas desativadas, nome de 80 letras e e-mail
  longo sem espaço: nenhum problema.

| Tamanho | E9 | E10 |
|---------|---:|----:|
| `main` | 390,29 kB | 391,53 kB |
| `styles` | 35,01 kB | 34,68 kB |
| Total inicial | 425,30 kB | 426,20 kB |
| Transferência estimada | 107,68 kB | 107,73 kB |

## E11 — Privacidade (T410)

**Data**: 2026-12-29 · sobre o commit `dbd8fad`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram |
| Vitest | 371 passaram (28 arquivos); eram 366 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 51 passaram em 2,9 min, em uma só execução, sem repetição; 1 é novo, em `keyboard-mobile.spec.ts` |

- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Dos testes anteriores, mudou só `e2e/privacy.spec.ts`, como previsto na tabela do `tasks.md`. Em
  `privacy.spec.ts` houve só acréscimos; a função de preparação foi dividida em duas.
- Privacidade já não estava em `LAYOUT_PENDING`; a lista não mudou.
- "Catálogo" era o nome do sistema em oito trechos, e todos passaram a "Castanha" (D-88). Nenhuma outra
  frase mudou.
- Os atalhos são links, e não botões como no modelo; a aparência é a mesma.
- Com a falha da configuração simulada, a tela foi vista em 1280, 768 e 320 px, e axe, rolagem lateral e
  área de toque foram conferidos: nenhum problema. Isso foi feito antes do último ajuste, que só aumentou
  o título "Nesta página" de 20 para 24 px, como no modelo. As suítes acima são posteriores a ele.

| Tamanho | E10 | E11 |
|---------|---:|----:|
| `main` | 391,53 kB | 393,02 kB |
| `styles` | 34,68 kB | 35,47 kB |
| Total inicial | 426,20 kB | 428,49 kB |
| Transferência estimada | 107,73 kB | 108,22 kB |

## E12 — Sair, Acesso recusado, Página restrita e Página não encontrada (T415)

**Data**: 2026-12-29 · sobre o commit `6b32229`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1372 passaram: 1362 em três grupos com bancos separados, 9 de desempenho e 1 de `test_layout.py` |
| Vitest | 379 passaram (28 arquivos); eram 371 |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 52 passaram em 2,8 min, com 3 processos, sem repetição; 1 é novo, em `keyboard-mobile.spec.ts` |

- `git diff --stat main -- backend infra` não mostra nada, e nenhuma dependência mudou.
- Nenhum teste anterior mudou, e `e2e/access.spec.ts` está sem alteração. Em `access.spec.ts` houve só
  acréscimos.
- `LAYOUT_PENDING` está vazia.
- Na primeira divisão do pytest em grupos simultâneos, 5 testes falharam, porque os grupos usavam ao mesmo
  tempo o bucket de testes e o último pedido guardado pelo `ai-stub`. Com tudo que usa os dois em um só
  grupo, todos passaram.
- O quadro das quatro telas é um só componente, `features/access/access-panel.ts`.
- As quatro telas, com os quatro motivos de recusa, foram vistas sem login ao lado do modelo em 1280, 768
  e 320 px. O espaço entre parágrafos é o das outras telas, 12 px; no modelo são 18 px.

| Tamanho | E11 | E12 |
|---------|---:|----:|
| `main` | 393,02 kB | 393,51 kB |
| `styles` | 35,47 kB | 35,68 kB |
| Total inicial | 428,49 kB | 429,20 kB |
| Transferência estimada | 108,22 kB | 108,35 kB |

## E13 — Fechamento (T417 a T426)

**Data**: 2026-12-29 · sobre o commit `9b716de`.

| Suíte | Resultado |
|-------|-----------|
| Backend (`pytest`) | 1373 passaram: 1363 em dois grupos com bancos separados (482 e 881), 9 de desempenho e 1 de `test_layout.py`, repetido com eles |
| Vitest | 379 passaram (28 arquivos) |
| `npm run lint` | sem erros |
| `npm run format:check` | sem erros |
| E2E + axe | 52 passaram em 2,7 min, com 3 processos, sem repetição |

- `git diff --stat main -- backend infra frontend/package.json frontend/package-lock.json
  frontend/angular.json` não mostra nada (SC-205).
- `LAYOUT_PENDING` foi removida de `frontend/e2e/a11y.ts` (T417). Todas as verificações valem agora em
  todas as telas e larguras.

### Estilos antigos (T418)

Busca em `frontend/src/`: nenhuma cor em hexadecimal fora do tema, nenhuma cor padrão do Tailwind, nenhum
`order-`, `*-reverse` ou `tabindex` positivo, nenhum endereço externo, nenhum componente ou variável de cor
sem uso e nada dos quadros de demonstração ou dos dados de exemplo do modelo. O único resto era o atalho
"Pular para o conteúdo", com `white` e `black` escritos em `app.css`: agora usa as variáveis do tema.

### Tamanho e tempos (T423)

| Tamanho | Partida (T301) | E12 | E13 |
|---------|---------------:|----:|----:|
| `main` | 356,90 kB | 393,51 kB | 393,54 kB |
| `styles` | 18,91 kB | 35,68 kB | 35,68 kB |
| Total inicial | 375,81 kB | 429,20 kB | 429,22 kB |
| Transferência estimada | 97,44 kB | 108,35 kB | 108,38 kB |

Desde o ponto de partida, a transferência estimada cresceu 10,94 kB, sem contar a letra e a imagem
(56.934 bytes). Os limites de `frontend/angular.json` não mudaram.

Tempos no navegador, do clique até a tela mostrar o resultado, com 5.694 ideias visíveis no Catálogo:

| Ação | Limite | Medidas | Mediana | Maior |
|------|-------:|--------:|--------:|------:|
| Votar, com um clique: média, total e nome na tela (SC-002) | 1.000 ms | 8 | 208 ms | 289 ms |
| Buscar (SC-009) | 2.000 ms | 6 | 129 ms | 267 ms |
| Mudar a ordem (SC-009) | 2.000 ms | 6 | 81 ms | 92 ms |
| Mudar o filtro (SC-009) | 2.000 ms | 6 | 62 ms | 81 ms |

As medidas são no ambiente local, sem a rede do tribunal. As 5.000 ideias criadas por `seed_ideas` foram
retiradas do banco de desenvolvimento depois delas. O cadastro em menos de 3 minutos (SC-001) está na
conferência humana (T425).

### Revisão de anonimato e segurança (T422)

Arquivos de `frontend/src/app/` lidos quanto aos quatro pontos de atenção do plan.md:

1. **Autor só pelo campo `author`**: o nome é escrito em três lugares, `idea.html`, `idea-card.ts` e
   `dashboard.ts`, sempre dentro de uma condição sobre `author`. Com ele nulo, só o Painel diz "Autor não
   revelado". O aviso de sigilo não diz nada sobre quem é o autor.
2. **Comentário ocultado sem nome**: todo rótulo, visível ou não, passa por uma só função em
   `comments.ts`, que escreve "um comentário ocultado" quando a API não envia o nome.
3. **Nada acionável na descrição**: o bloco só tem textos e selos; um teste de `idea.spec.ts` recusa link,
   botão ou `tabindex` nele.
4. **Nenhum caminho novo de anexo**: imagem, vídeo e "Baixar" usam o `download_url` da API. Não há
   `iframe`, `embed`, `object`, `innerHTML` nem anexo em nova aba; o PDF só é baixado.

Nenhum problema encontrado.

### Conferência humana (T425)

Conferida e aprovada pelo responsável em 2026-12-29, pelo roteiro do
[quickstart](../specs/002-redesign-interface/quickstart.md), cenários 5 e 6, e pelo cadastro em menos de
3 minutos (SC-001 da spec 001). O responsável informou a aprovação do conjunto, sem o tempo medido no
cadastro nem o leitor de tela usado.

### Aprovação visual final (T426)

Todas as telas de FR-201, comparadas com o modelo em 1280, 768 e 320 px, foram aprovadas pelo responsável
em 2026-12-29 (SC-201, SC-210).

### Conferência das diferenças (T419)

As 96 linhas de [diferencas.md](../specs/002-redesign-interface/diferencas.md) foram conferidas: as 94 do
plano e as duas da E8. Cada uma foi vista na aplicação em execução, com um roteiro no navegador, como
visitante, `servidor1`, `servidor2`, `lab1` ou `gestor1`. "Simulado" indica que a resposta da API foi
trocada no navegador; "(teste)", que essa parte foi conferida só pelo teste indicado. Todas estão conforme
a decisão.

| Nº | O que foi visto | Teste que protege |
|----|-----------------|-------------------|
| D-01 | O logotipo leva ao Início | `app.spec.ts` |
| D-02 | "Início / Catálogo / Ideia" acima do título | `page-band.spec.ts`, `idea.spec.ts` |
| D-03 | Ideia marca "Catálogo"; cadastro e rascunho marcam "Minhas ideias" | `app.spec.ts`, `idea.spec.ts` |
| D-04 | Item atual com fundo e sublinhado | `app.spec.ts`, `layout.spec.ts` |
| D-05 | Em 320 px, "Menu" abre os itens, o nome e "Sair"; o visitante vê só "Entrar" | `app.spec.ts`, `layout.spec.ts`, `keyboard-mobile.spec.ts` |
| D-06 | Início com a abertura e a castanha, sem a faixa | `home.spec.ts` |
| D-07 | Quem entrou vê o menu e "Sair" também no Início e no Acesso recusado | `app.spec.ts` |
| D-08 | Título "Toda ideia nasce de uma semente" | `home.spec.ts` |
| D-09 | Texto de apresentação do modelo | `home.spec.ts` |
| D-10 | Três blocos, com os textos do modelo | `home.spec.ts` |
| D-11 | Frase mantida abaixo dos blocos, sem o título | `home.spec.ts` |
| D-12 | "Entrar com a conta institucional", também na falha de entrada | `home.spec.ts` |
| D-13 | Digitar não faz pedido à API; "Buscar" faz um | `catalog.spec.ts`, `us4-catalog.spec.ts` |
| D-14 | Exemplo "Palavra do título ou da descrição" | `catalog.spec.ts` |
| D-15 | Clicar no canto do cartão abre a ideia | `idea-card.spec.ts`, `layout.spec.ts` |
| D-16 | Selo, votos e estrelas; "Nota … de 5" só para leitor de tela | `score-badge.spec.ts` |
| D-17 | Autor no cartão só quando a API o envia | `catalog.spec.ts`, `idea-card.spec.ts` |
| D-18 | "Ocultada pela moderação" no Catálogo e em "Minhas ideias" | `idea-card.spec.ts` |
| D-19 | "… ideias encontradas. Mostrando 1 a 20 de …" | `catalog.spec.ts` |
| D-20 | "Nenhuma ideia encontrada." | `catalog.spec.ts` |
| D-21 | Votação à esquerda e logo depois da descrição na leitura | `idea.spec.ts`, `layout.spec.ts` |
| D-22 | "4,0 de 5", estrelas e "1 voto" | `vote-panel.spec.ts`, `us2-vote.spec.ts` |
| D-23 | "…só você vê a sua." | `vote-panel.spec.ts` |
| D-24 | Nomes recolhidos, que abrem com um clique | `vote-panel.spec.ts` |
| D-25 | Sem votos, só "Sem avaliações" | `vote-panel.spec.ts` |
| D-26 | Com nota 4, quatro estrelas cheias e uma vazada | `star-rating.spec.ts`, `stars.spec.ts` |
| D-27 | "1 estrela" a "5 estrelas" | `star-rating.spec.ts` |
| D-28 | O quadrado abre a imagem inteira na janela | `attachments.spec.ts`, `layout.spec.ts` |
| D-29 | "Baixar" ao lado do nome; o nome não é link | `attachments.spec.ts`, `us1-idea.spec.ts` |
| D-30 | Tamanho em KB, sem casa decimal | `format.spec.ts`, `attachments.spec.ts` |
| D-31 | Sugestões em um texto só, com as quebras de linha (resposta da IA simulada) | `idea.spec.ts` |
| D-32 | A janela diz o título: "… passará de …" | nenhum para o título; `prioritize.spec.ts` confere o resto da janela |
| D-33 | "Responder" antes de "Ocultar comentário" | `comments.spec.ts` |
| D-34 | Dois níveis de recuo; os mais fundos dizem "em resposta a …" | `comments.spec.ts` |
| D-35 | "Sua resposta a um comentário ocultado" | `comments.spec.ts` |
| D-36 | "Escreva o comentário antes de enviar." | `comments.spec.ts` |
| D-37 | "Próximo passo" à esquerda e logo depois da descrição | `idea.spec.ts`, `keyboard-mobile.spec.ts` |
| D-38 | "Publicar a ideia?" e "Excluir o rascunho?" na janela do sistema | `idea.spec.ts`, `us1-idea.spec.ts` |
| D-39 | Caixa da IA marcada | `idea-editor.spec.ts` |
| D-40 | Título do modelo e frase atual | `us1-components.spec.ts` |
| D-41 | Os dois avisos em "Antes de escrever" | `idea-editor.spec.ts` |
| D-42 | Dica sem o limite | `idea-editor.spec.ts` |
| D-43 | "Até 5 anexos, com até…" | `us1-components.spec.ts` |
| D-44 | "Anexos já enviados" separados dos arquivos a enviar | `idea-editor.spec.ts` |
| D-45 | "Rascunhos" e depois "Publicadas" | `my-ideas.spec.ts` |
| D-46 | Nenhum "Autor:" | `my-ideas.spec.ts` |
| D-47 | Barras com o número, sem tabela | `dashboard.spec.ts` |
| D-48 | Lista numerada, com selo e barras da IA | `dashboard.spec.ts`, `us6-dashboard.spec.ts` |
| D-49 | Frase com o desempate | `dashboard.spec.ts` |
| D-50 | "Avaliação gerada automaticamente por IA…" | `dashboard.spec.ts` |
| D-51 | "execução (5 = rápida)", "viabilidade técnica" e "Sem avaliação da IA" | `dashboard.spec.ts` |
| D-52 | "Um voto conta na data da última alteração." | `dashboard.spec.ts` |
| D-53 | "1.202" (total simulado) | `dashboard.spec.ts` |
| D-54 | "Incluir pessoas" primeiro; cada perfil com a sua explicação | `roles.spec.ts` |
| D-55 | Textos do modelo; a busca vazia lista todos | `roles.spec.ts` |
| D-56 | "Castanha" nos motivos de recusa | `access.spec.ts` |
| D-57 | "Voltar ao catálogo" com aparência de botão, ainda link | `access.spec.ts` |
| D-58 | Contadores nos dois campos, sem fala | `idea-editor.spec.ts` |
| D-59 | "Cancelar" sai direto sem nada escrito e pergunta se houver | `idea-editor.spec.ts` |
| D-60 | "Salvar não publica" | `idea-editor.spec.ts` |
| D-61 | "É opcional e serve só de orientação." | `idea-editor.spec.ts` |
| D-62 | Aviso de sigilo só até o autor ser revelado | `idea.spec.ts` |
| D-63 | Curadoria e IA dizem quem as vê | `curation.spec.ts`, `idea.spec.ts` |
| D-64 | "Decisão da Gestão" só para a Gestão | `idea.spec.ts` |
| D-65 | Selo junto do status, além do aviso | `idea.spec.ts` |
| D-66 | Frase dos rascunhos e "Continuar editando", que abre a edição | `my-ideas.spec.ts` |
| D-67 | Nota e votos nos cartões | `my-ideas.spec.ts`, `idea-card.spec.ts` |
| D-68 | "Etapa 1 de 6"; arquivada sem a barra (teste) | `progress-steps.spec.ts`, `idea-card.spec.ts` |
| D-69 | "…no total de … ideias publicadas e não ocultadas." | `dashboard.spec.ts` |
| D-70 | "Nesta página", com seis atalhos | `privacy.spec.ts` |
| D-71 | "Pular para o conteúdo" é a primeira parada do teclado; região falada presente | `app.spec.ts`, `privacy.spec.ts` (E2E) |
| D-72 | "Sua sessão terminou.", com os dois botões | `core.spec.ts`, `a11y.spec.ts` |
| D-73 | Fora do ar e falha de conexão simuladas | `app.spec.ts`, `catalog.spec.ts` |
| D-74 | "Ver as ideias" | `home.spec.ts` |
| D-75 | "Próxima" na primeira página; Catálogo vazio (teste) | `catalog.spec.ts` |
| D-76 | "Sua nota: 4 de 5…", também com a votação encerrada | `vote-panel.spec.ts` |
| D-77 | Aviso do Laboratório; painel de emergência e saída do Laboratório (teste) | `vote-panel.spec.ts` |
| D-78 | Anexos não considerados, provedor externo e "Tentar de novo" em ideia publicada (respostas simuladas) | `idea.spec.ts` |
| D-79 | Lembrete de sigilo no formulário de resposta | `comments.spec.ts` |
| D-80 | "Seu texto não foi enviado:", com o texto | `comments.spec.ts` |
| D-81 | "(Laboratório de Inovação, autor da ideia)" (histórico simulado) | `curation.spec.ts` |
| D-82 | O sexto arquivo é recusado com aviso; arquivo grande (teste) | `us1-components.spec.ts` |
| D-83 | "Enviando f1.png…" e "Esta ideia já foi publicada…" | `idea-editor.spec.ts` |
| D-84 | "Mostrando as 100 mais recentes, de 712." | `my-ideas.spec.ts` |
| D-85 | Páginas do ranking e erro das datas; Painel vazio (teste) | `dashboard.spec.ts` |
| D-86 | "Mostrando 5 de 61. Refine a busca…" (total simulado) | `roles.spec.ts` |
| D-87 | Aviso com a configuração indisponível | `privacy.spec.ts` |
| D-88 | "Castanha" na Privacidade, no aviso de fora do ar, na falha de conexão e na aba | `access.spec.ts`, `app.spec.ts`, `core.spec.ts`, `privacy.spec.ts` |
| D-89 | Janela com os textos decididos | `idea-editor.spec.ts`, `confirm-dialog.spec.ts` |
| D-90 | A janela tem o nome do anexo; falha do vídeo (teste) | `attachments.spec.ts`, `layout.spec.ts` |
| D-91 | Aviso em "Anexos já enviados" | `idea-editor.spec.ts` |
| D-92 | "1.202 votos" (total simulado) | `format.spec.ts`, `score-badge.spec.ts` |
| D-93 | A ideia abre no alto; "voltar" retoma a posição | `layout.spec.ts` |
| D-94 | "Até 10.000 caracteres." na descrição do campo | `idea-editor.spec.ts` |
| D-95 | "Arquivar" depois de "Levar à gestão" | `curation.spec.ts` |
| D-96 | Mudança primeiro; data e pessoa embaixo | `curation.spec.ts` |
