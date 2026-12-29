# Implementation Plan: Redesign da Interface do Castanha

**Branch**: `002-redesign-interface` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/002-redesign-interface/spec.md`, mais a diretriz do
solicitante para o plano: *"Manter Angular e Tailwind, sem biblioteca de componentes nova. As fontes
devem ser servidas pela própria aplicação, sem depender da internet. Entregar por etapas, tela a
tela, com os testes atuais passando."*

## Summary

O Modelo G vira a interface do Castanha. Só o frontend muda: backend, API, permissões e anonimato
ficam como estão.

Abordagem técnica:

- **Visual**: as cores, a letra e as medidas do modelo viram variáveis do tema do Tailwind, em um só
  arquivo. Os tons que não atingem o contraste do eMAG são ajustados (R202, R203).
- **Letra**: um arquivo Nunito de 40 KB, guardado no repositório com a sua licença e servido pela
  aplicação (R201).
- **Topo**: o cabeçalho fica no componente raiz. A faixa de título é um componente usado por todas
  as telas, menos o Início (R204).
- **Componentes próprios**: faixa de título, selo de status, selo de nota, estrelas, barra de etapas,
  cartão de ideia e janela. A janela de confirmação atual cede a sua base para a janela de anexo
  (R207, R208).
- **Entrega**: 14 etapas, E0 a E13. Cada uma termina com todas as suítes passando.

## Technical Context

**Language/Version**: TypeScript 5.9, Angular 21 LTS. O backend (Python 3.14) não muda.

**Primary Dependencies**: Angular e Tailwind CSS 4, já existentes. **Nenhuma dependência nova.**

**Storage**: N/A. Nenhum dado novo, migração ou variável de ambiente.

**Testing**: Vitest (componentes) e Playwright + @axe-core/playwright (jornadas, acessibilidade,
larguras e pedidos externos). O pytest do backend roda sem alteração, como prova de que as regras não
mudaram. Tudo pelo Docker Compose.

**Target Platform**: navegadores atuais, no computador e no celular; nginx em contêiner.

**Project Type**: aplicação web (API Django + SPA Angular); esta funcionalidade altera só a SPA.

**Performance Goals**: os da spec 001: voto refletido em até 1 s (SC-002) e busca em até 2 s (SC-009).
Letra e imagem da castanha somam menos de 60 KB e ficam em cache.

**Constraints**:

- Nenhum pedido a serviços de fora do Castanha (FR-206, SC-207).
- Uso a partir de 320 px e com ampliação de 200%, sem rolagem horizontal da página (FR-224).
- Contraste mínimo de 4,5:1 em textos e 3:1 em bordas, símbolos e foco (FR-221, FR-222).
- Área de toque de 44 por 44 px no celular (FR-225).
- Os limites de tamanho do build em `frontend/angular.json` não são aumentados.

**Scale/Scope**: 14 telas, 88 diferenças já decididas em [diferencas.md](diferencas.md) e 6
encontradas neste plano (D-89 a D-94).

Não restou nenhum `NEEDS CLARIFICATION`: as escolhas estão em [research.md](./research.md) (R201 a
R212).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Verificado contra a constituição **1.6.0**.

| Princípio / Restrição | Como o plano atende | Situação |
|-----------------------|---------------------|----------|
| **I. TDD** | Em cada etapa, os testes são escritos ou alterados primeiro e vistos falhar. Um teste atual só muda quando uma diferença decidida o contradiz (ver "Testes atuais"). | ✅ |
| **II. A IA apenas orienta** | Nada muda no envio nem no uso da IA. O aviso "gerada automaticamente… apenas uma orientação" continua junto das notas, na ideia e no painel (D-50). | ✅ |
| **III. Avaliação imparcial** | A tela só mostra o autor que a API entrega. Nenhum componente novo recebe ou deduz autoria. As suítes de anonimato passam sem alteração (SC-205), e os testes de tela cobrem também o texto só para leitor de tela (FR-228). | ✅ |
| **IV. Pouco atrito e acessibilidade** | O voto continua com um clique. Os passos a mais estão justificados na spec. axe em duas larguras, foco, teclado, contraste e área de toque são verificados em cada etapa (R210). | ✅ |
| **V. Segurança e LGPD** | A entrega dos anexos não muda. A janela só mostra imagem e vídeo, pelo mesmo endereço de download; o PDF continua só para baixar (R208). Sem a letra do Google, o endereço de rede do servidor não vai a terceiros. | ✅ |
| **VI. Simplicidade** | Nenhuma dependência, serviço ou camada nova. Estilos em variáveis do próprio Tailwind. A decisão vira o ADR 0010, e o README é atualizado. | ✅ |
| Angular LTS + Tailwind | Mantidos. | ✅ |
| Docker Compose para dev e testes | Mantido, sem serviço novo. | ✅ |
| Idioma | Interface em pt-BR; código em inglês. | ✅ |

**Resultado do gate (pré-pesquisa)**: aprovado, sem violações.

**Reavaliação pós-design (Fase 1)**: aprovado. Pontos de atenção para a revisão de código:

1. **Autor no cartão** (D-17): mostrar só o `author` recebido da API. Com `author` nulo, o painel diz
   "Autor não revelado", e as demais telas não dizem nada.
2. **Comentário ocultado** (D-35): o rótulo de quem responde nunca traz o nome a quem não o recebe da
   API.
3. **Ordem de leitura na ideia** (D-21, FR-220): a posição na lateral é feita só com a grade do CSS. Se
   um elemento acionável entrar no bloco da descrição, a ordem do foco deixa de valer (R206).
4. **Janela de anexo**: nenhum caminho novo de entrega, e PDF nunca em `iframe`, `embed` ou nova aba.

## Etapas de entrega

Regras de todas as etapas:

- Começa com os testes da etapa falhando e termina com **todas** as suítes passando.
- Termina também com a comparação da tela com o modelo pelo responsável (SC-210).
- É um conjunto próprio de commits e pode ser integrada sozinha. As telas ainda não refeitas
  continuam funcionando, com as cores e o topo novos.
- A tela só está pronta em 320, 768 e 1280 px, com teclado e sem erros do axe (US5).

| Etapa | Tela ou parte | História | Diferenças resolvidas |
|-------|---------------|----------|-----------------------|
| E0 | Base: variáveis do tema, letra, imagem, botões, campos, avisos e verificações dos testes E2E | US1, US5 | — |
| E1 | Cabeçalho, menu, faixa de título em todas as telas, rodapé e avisos gerais | US1 | D-01 a D-05, D-07, D-71 a D-73, D-93; D-88 nos avisos gerais |
| E2 | Início | US2 | D-06, D-08 a D-12, D-74 |
| E3 | Catálogo | US2 | D-13 a D-20, D-75, D-92 |
| E4 | Ideia: descrição, votação, anexos e discussão | US2 | D-21 a D-30, D-33 a D-36, D-62, D-65, D-76, D-77, D-79, D-80, D-90 |
| E5 | Rascunho e avaliação da IA | US3 | D-31, D-37, D-38, D-63 (IA), D-78 |
| E6 | Cadastrar ideia e Editar rascunho | US3 | D-39 a D-44, D-58 a D-61, D-82, D-83, D-89, D-91, D-94 |
| E7 | Minhas ideias | US3 | D-45, D-46, D-66 a D-68, D-84 |
| E8 | Curadoria e Decisão da Gestão, na ideia | US4 | D-32, D-63 (Curadoria), D-64, D-81 |
| E9 | Painel da Gestão | US4 | D-47 a D-53, D-69, D-85 |
| E10 | Perfis | US4 | D-54, D-55, D-86 |
| E11 | Privacidade | US1 | D-70, D-87; D-88 no texto da página |
| E12 | Sair, Acesso recusado, Página restrita e Página não encontrada | US1 | D-56, D-57; D-88 no título da aba do acesso recusado |
| E13 | Fechamento: retirada dos estilos antigos, conferência das 94 diferenças, leitor de tela, ampliação de 200% e aprovação final | Todas | Todas |

E0 e E1 vêm primeiro. E3 vem antes de E4, que usa o selo e as estrelas, e de E7, que usa o mesmo
cartão. E4 vem antes de E5 e E8, que usam a mesma página. E5 vem antes de E6, que altera a mesma janela
de confirmação, e de E9, que usa a mesma barra. E2, E10, E11 e E12 só dependem de E1 e podem trocar de
ordem.

## Testes atuais

"Testes atuais passando" significa:

- **Backend: nenhum teste muda.** Se um precisar mudar, a etapa saiu do escopo (FR-202, SC-205).
- **Frontend: um teste só muda quando afirma um texto ou uma estrutura que uma diferença decidida
  troca.** O commit cita o número da diferença. Nenhum teste é apagado sem outro que verifique o
  mesmo comportamento.

Mudanças previstas, levantadas nos testes de hoje:

| Etapa | Teste | O que muda | Motivo |
|-------|-------|------------|--------|
| E1 | `app.spec.ts` | "Castanha" passa de `header p` para o link do logotipo; o menu é procurado pelo nome "Principal", porque o caminho de navegação também é um `nav` | D-01, D-02 |
| E1 | `privacy.spec.ts` | Só a preparação: passa a ter um roteador, porque o caminho de navegação tem links | D-02 |
| E2 | `home.spec.ts` | Título do Início e texto do botão de entrar | D-08, D-12 |
| E4 | `vote-panel.spec.ts`, `us2-vote.spec.ts` | "avaliações" vira "votos"; some "Ninguém avaliou ainda" | D-22, D-25 |
| E4 | `us1-idea.spec.ts` | O link de download passa a se chamar "Baixar anexo-…" | D-29 |
| E5 | `idea.spec.ts`, `us1-idea.spec.ts` | A confirmação sai da janela do navegador e vai para a do sistema | D-38 |
| E6 | `us1-components.spec.ts` | "até 5 anexos" vira "Até 5 anexos" | D-43 |
| E9 | `dashboard.spec.ts`, `us6-dashboard.spec.ts` | Linhas da tabela viram itens de lista; ordem e textos do item | D-48, D-51 |
| E10 | `roles.spec.ts`, `us5-curation.spec.ts`, `a11y.spec.ts` | "catálogo" vira "Castanha" na ajuda; nome dos botões de conceder | D-55 |
| E11 | `e2e/privacy.spec.ts` | "enquanto o catálogo existir" vira "enquanto o Castanha existir" | D-88 |

Escolhas feitas para não mexer nos demais testes: o caminho de navegação não usa lista, o status
continua em `<strong>`, o link do cartão tem só o título como nome e as estrelas continuam sendo os
caracteres ★ e ☆.

## Project Structure

### Documentation (this feature)

```text
specs/002-redesign-interface/
├── plan.md              # Este arquivo
├── spec.md
├── diferencas.md        # D-01 a D-94 (D-89 a D-94 acrescentadas por este plano)
├── research.md          # Fase 0: decisões R201 a R212
├── data-model.md        # Fase 1: dados que as telas usam e derivam (nada persistido)
├── quickstart.md        # Fase 1: roteiro de validação
├── contracts/
│   └── ui.md            # Fase 1: tema, componentes e topo de cada tela
├── modelo/              # Referência visual aprovada
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Source Code (repository root)

```text
frontend/
├── public/
│   ├── fonts/OFL.txt                 # novo: licença da letra
│   └── images/castanha-v1.webp       # novo: 17 KB, a partir de modelo/castanha.png
├── src/
│   ├── styles.css                    # tema, base e classes comuns
│   ├── fonts/nunito-latin-wght-normal.woff2   # novo
│   └── app/
│       ├── app.{ts,html,css}         # cabeçalho, menu, rodapé
│       ├── app.routes.ts             # seção do menu de cada rota
│       ├── app.config.ts             # posição da rolagem ao trocar de tela
│       ├── core/
│       │   ├── format.ts             # votos, contagens e tamanhos
│       │   └── navigation.ts         # novo: seção atual do menu
│       ├── shared/
│       │   ├── page-band/            # novo: faixa de título
│       │   ├── modal/                # novo: base das janelas
│       │   ├── status-badge.ts       # novo
│       │   ├── score-badge.ts        # novo: nota, votos ou "Sem avaliações"
│       │   ├── stars.ts              # novo: estrelas só de leitura
│       │   ├── progress-steps.ts     # novo: "Etapa N de 6"
│       │   ├── meter.ts              # novo: barra ao lado de um número
│       │   ├── idea-card.ts          # novo: Catálogo e Minhas ideias
│       │   ├── confirm-dialog/       # passa a usar modal/
│       │   └── idea-list.ts          # removido em E7
│       └── features/
│           ├── idea/attachments/     # novo: linhas de anexo e janela
│           └── <demais telas>        # alteradas no lugar
└── e2e/
    ├── a11y.ts                       # axe em duas larguras, rolagem e área de toque
    ├── layout.spec.ts                # novo: topo igual, menu do celular, pedidos externos
    └── keyboard-mobile.spec.ts       # novo: jornadas por teclado na largura de celular

docs/adr/0010-interface-propria-com-tailwind.md   # novo
README.md, CLAUDE.md                               # atualizados
```

**Structure Decision**: a estrutura atual do frontend é mantida: `core/`, `shared/` e uma pasta por
tela em `features/`. O que aparece em mais de uma tela vai para `shared/`; o resto fica na própria
tela. `backend/` e `infra/` não são alterados.

## Complexity Tracking

Sem violações a justificar.
