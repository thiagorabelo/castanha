# Contrato da interface

**Data**: 2026-12-26 | **Plano**: [../plan.md](../plan.md)

O que todas as telas têm de cumprir. A API não muda: vale
[contracts/api.md da spec 001](../../001-catalogo-ideias-mvp/contracts/api.md). Os textos estão em
[diferencas.md](../diferencas.md).

## Tema

Variáveis de `frontend/src/styles.css`. Nenhum componente escreve cor em hexadecimal nem usa as cores
padrão do Tailwind (`blue-800`, `gray-300`).

| Variável | Valor | Uso |
|----------|-------|-----|
| `--color-brand` | `#17372f` | cabeçalho, faixa, rodapé, botão de apoio |
| `--color-brand-soft` | `#2b5649` | fundo do item atual do menu |
| `--color-brand-mid` | `#2f6b58` | barras |
| `--color-accent` | `#f7a93a` | botão principal |
| `--color-on-accent` | `#241300` | texto do botão principal |
| `--color-ink` | `#17241f` | texto |
| `--color-ink-soft` | `#46584f` | texto secundário |
| `--color-surface` | `#f1f5f2` | cartões e quadros |
| `--color-surface-hover` | `#e3ece6` | cartão sob o ponteiro |
| `--color-aside` | `#fff1da` | quadros laterais |
| `--color-warn` | `#ffe2b5` | avisos, selo de nota |
| `--color-on-warn` | `#5c2c00` | texto do selo "Em avaliação" (R203) |
| `--color-danger` | `#8a1c12` | erros e ações que ocultam ou excluem |
| `--color-success` | `#1c7a4b` | selo "Implantada" |
| `--color-star` | `#c65a00` | estrela cheia |
| `--color-line` | `#6f8079` | bordas de campos e estrela vazada (ajustada, R203) |
| `--color-track` | `#d3ddd7` | trilho das barras e divisórias |
| `--color-badge` | `#dbe5df` | selo neutro |
| `--color-focus`, `--color-focus-ring` | `#d97706`, `#111827` | anel duplo de foco |
| `--font-sans` | Nunito, `system-ui`, `sans-serif` | todos os textos |
| `--radius-field`, `--radius-card` | `0.625rem`, `1rem` | cantos de campos e avisos; de cartões e quadros |
| `--shadow-raised` | `0 6px 24px #17372f26` | quadro que sobe sobre a faixa |
| `--breakpoint-md` | `47.5625rem` | celular até 760 px |
| `--breakpoint-lg` | `56.3125rem` | painel estreito até 900 px |

## Topo de cada tela

| Endereço | Caminho | Título | Ação | Menu marcado |
|----------|---------|--------|------|--------------|
| `/` | — (abertura) | Toda ideia nasce de uma semente | Entrar ou "Ver as ideias" | — |
| `/ideias` | Início / Catálogo | Catálogo de ideias | Cadastrar ideia | Catálogo |
| `/ideias/:id`, publicada | Início / Catálogo / Ideia | título da ideia | — | Catálogo |
| `/ideias/:id`, rascunho | Início / Minhas ideias / Rascunho | título da ideia | — | Minhas ideias |
| `/ideias/nova` | Início / Minhas ideias / Cadastrar ideia | Cadastrar ideia | — | Minhas ideias |
| `/ideias/:id/editar` | Início / Minhas ideias / Editar rascunho | Editar rascunho | — | Minhas ideias |
| `/minhas-ideias` | Início / Minhas ideias | Minhas ideias | Cadastrar ideia | Minhas ideias |
| `/painel` | Início / Painel da Gestão | Painel da Gestão | — | Painel da Gestão |
| `/perfis` | Início / Perfis | Perfis | — | Perfis |
| `/privacidade` | Início / Privacidade | Privacidade | — | — |
| `/sair` | Início / Sair | Sair do Castanha? | — | — |
| `/acesso-recusado` | Início / Acesso | conforme o motivo | — | — |
| `/sem-permissao` | Início / Página restrita | Página restrita | — | — |
| outro endereço | Início / Página não encontrada | Página não encontrada | — | — |

Enquanto a ideia carrega ou se ela não for encontrada, o título é "Ideia" e o caminho é "Início /
Catálogo / Ideia".

**Cabeçalho**

- O que ele mostra depende de a pessoa ter entrado, nunca da tela (D-07).
- Quem entrou: logotipo, itens do perfil, nome e "Sair". Até 760 px: logotipo e botão "Menu".
- Quem não entrou: logotipo e "Entrar", em qualquer largura.
- Altura mínima de 72 px.

**Faixa**

- Mesma altura mínima em todas as telas. Só cresce com título longo, que quebra em qualquer ponto se
  for preciso.
- O `<h1>` pode receber foco por código. As ações que retiram o botão acionado levam o foco a ele, como
  hoje.
- No computador, o primeiro quadro da tela pode subir 56 px sobre a faixa, como no modelo.

## Componentes comuns

| Componente | Entrada | Garante |
|------------|---------|---------|
| `app-page-band` | título, caminho, tela atual; ação como conteúdo | um só `<h1>`; `aria-current="page"` na tela atual |
| `app-status-badge` | status | texto do status em `<strong>`; a cor só reforça |
| `app-score-badge` | média, votos | regras de "Nota e votos" do [data-model](../data-model.md#nota-e-votos) |
| `app-stars` | média | escondido do leitor de tela; cheia e vazada têm formas diferentes |
| `app-progress-steps` | status | "Etapa N de 6"; nada para arquivada e rascunho |
| `app-meter` | valor, máximo | só o desenho, escondido do leitor de tela; quem usa escreve o número ao lado |
| `app-idea-card` | `IdeaSummary`; opções para mostrar autor e etapa | um link, com o título como nome; o cartão inteiro clicável |
| `app-modal` | título | foco dentro, Esc fecha, foco volta a quem abriu, `aria-modal` |
| `app-confirm-dialog` | as atuais, mais o texto de desistir | comportamento atual, sobre `app-modal` |

`app-star-rating` (voto) mantém entradas, saídas, `radiogroup` e os nomes "1 estrela" a "5 estrelas"
(D-26, D-27).

## Regras de toda tela

1. Um `<h1>`, e títulos sem pular nível.
2. A ordem do HTML é a de leitura e a do foco (FR-220). Não usar `order`, `*-reverse` nem `tabindex`
   positivo. A única troca de posição por grade é a da página da ideia (R206).
3. Botões, campos e itens de menu com 44 por 44 px, no mínimo, no celular.
4. Texto escrito por pessoas (títulos, nomes, anexos, comentários) quebra em qualquer ponto; nunca é
   cortado.
5. Espera, erro, vazio e "Mostrando N de M" existem em toda tela que os tem hoje (FR-227).
6. Nenhum endereço externo em `src`, `href` de estilo, `url()` ou `@import`.
7. Bloco restrito diz quem o vê (D-63, D-64).
8. O nome do autor só é escrito a partir do campo `author` da API, em texto visível ou não (FR-228).
9. Contador de caracteres sem `aria-live`. O limite é dito uma vez, na descrição do campo (D-58, D-94).
