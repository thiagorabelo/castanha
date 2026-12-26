# Pesquisa: Redesign da Interface do Castanha

**Data**: 2026-12-26 | **Plano**: [plan.md](./plan.md)

As decisões começam em R201, para não se confundirem com as da spec 001 (R1 a R14), citadas no
código.

## R201. Letra servida pela aplicação (FR-206, SC-207)

**Decisão**: guardar no repositório um único arquivo, `nunito-latin-wght-normal.woff2` (39.896 bytes),
do pacote `@fontsource-variable/nunito` 6.0.0, e declará-lo com `@font-face` em
`frontend/src/styles.css`, com `font-display: swap` e o `unicode-range` do pacote. A licença vai junto,
em `frontend/public/fonts/OFL.txt`.

**Justificativa**:

- A Nunito tem licença SIL OFL 1.1, que permite usar e distribuir a letra com o produto, desde que a
  licença a acompanhe. Isso confirma a premissa da spec.
- O arquivo é variável: cobre os pesos 400, 600, 700 e 800 do modelo de uma vez.
- O conjunto latino cobre o português. Os símbolos `→`, `★` e `☆` ficam fora dele e usam a letra do
  sistema.
- Em `src/`, o build põe um código no nome do arquivo. O nginx já entrega `.woff2` com cache de um ano.
- Sem a letra, os textos usam `system-ui` e continuam legíveis.

**Alternativas consideradas**:

- **Google Fonts, como no modelo**: envia pedidos para fora e depende da internet. Proibido pelo
  FR-206.
- **Pacote npm como dependência**: traz 12 arquivos, dos quais só um seria usado, e mais uma
  dependência a manter.
- **Letra do sistema**: não segue o modelo aprovado.

## R202. Aparência no tema do Tailwind (FR-203)

**Decisão**: as cores, a letra, os raios, a sombra e os pontos de quebra do modelo ficam em `@theme`,
em `styles.css`, com nomes pelo uso (`brand`, `accent`, `surface`). As classes que já existem
(`.button`, `.button-secondary`, `.link`, `.field`, `.notice`, `.error`) mantêm o nome e ganham a nova
aparência. O restante usa as classes do Tailwind em cada componente.

Pontos de quebra: `--breakpoint-md: 47.5625rem` (761 px) e `--breakpoint-lg: 56.3125rem` (901 px).
Assim, `max-md:` vale até 760 px, a largura de "celular" da spec, e `max-lg:` até 900 px, usada pelo
painel. A unidade é `rem`, como a do Tailwind, para que a ordem entre os pontos de quebra se mantenha.

**Justificativa**: trocar as classes comuns muda as cores de todas as telas de uma vez. As telas ainda
não refeitas não destoam entre uma etapa e outra.

**Alternativas consideradas**:

- **Copiar o CSS do modelo**: o modelo não é código do produto. Suas classes curtas (`.w`, `.sc`)
  seriam uma segunda linguagem ao lado do Tailwind.
- **Biblioteca de componentes**: vedada pela diretriz do solicitante.

## R203. Contraste das cores do modelo (FR-221 a FR-223)

**Decisão**: usar as cores do modelo, com os ajustes da tabela. Os valores foram calculados pela
fórmula das WCAG.

| Uso | Modelo | Contraste | Mínimo | No produto |
|-----|--------|-----------|--------|------------|
| Texto sobre branco | `#17241f` | 16,05 | 4,5 | Igual |
| Texto secundário sobre cartão | `#46584f` / `#f1f5f2` | 6,89 | 4,5 | Igual |
| Branco sobre verde | `#ffffff` / `#17372f` | 12,93 | 4,5 | Igual |
| Botão principal | `#241300` / `#f7a93a` | 9,15 | 4,5 | Igual |
| Selo "Em avaliação" | `#5c2c00` / `#ffe2b5` | 9,25 | 4,5 | Igual |
| Selo "Implantada" | `#ffffff` / `#1c7a4b` | 5,34 | 4,5 | Igual |
| Estrela escolhida, no cartão | `#c65a00` / `#f1f5f2` | 3,92 | 3 | Igual |
| Estrela não escolhida, no cartão | `#c9d2cd` / `#f1f5f2` | 1,40 | 3 | `#6f8079` (3,79), vazada |
| Estrela não escolhida, na lateral | `#a98d67` / `#fff1da` | 2,82 | 3 | `#6f8079` (3,74), vazada |
| Borda de campo sobre branco | `#80918a` | 3,31 | 3 | `#6f8079` (4,17) |
| Borda de campo sobre cartão | `#80918a` / `#f1f5f2` | 3,01 | 3 | `#6f8079` (3,79) |
| Item atual do menu | `#2b5649` / `#17372f` | 1,56 | 3 | Igual, mais sublinhado branco (D-04) |
| Barra sobre o trilho | `#2f6b58` / `#d3ddd7` | 4,49 | 3 | Igual, com o número ao lado |

**Foco**: continua o anel duplo de hoje, laranja `#d97706` por dentro e escuro `#111827` por fora.
Nenhuma das cores serve sozinha para todos os fundos, mas em cada fundo uma delas passa de 3:1:

| Fundo | Laranja | Escuro |
|-------|---------|--------|
| Branco | 3,19 | 17,74 |
| Lateral `#fff1da` | 2,86 | acima de 3 |
| Cartão `#f1f5f2` | 2,90 | acima de 3 |
| Verde `#17372f` | 4,06 | 1,37 |

**Sublinhado no item atual do menu, em vez de negrito**: os dois atendem à D-04 ("como o negrito"). O
negrito alarga o texto e empurra os itens seguintes ao trocar de tela, o que contraria o SC-202.

**Alternativa considerada**: escurecer também o laranja das estrelas. Não é preciso: já passa de 3:1.

## R204. Cabeçalho, faixa de título e seção do menu (FR-207 a FR-209, FR-211)

**Decisão**:

- O cabeçalho, o menu e o rodapé continuam no componente raiz (`app.html`).
- A faixa é o componente `app-page-band`, que cada tela usa no começo do seu conteúdo. Recebe o
  título e o caminho; a ação principal entra como conteúdo. O `<h1>` fica dentro dela.
- `<main>` passa a ocupar a largura toda. A largura máxima de 1160 px vai para a classe `.wrap`.
- Cada rota declara a sua seção do menu em `data`. A página `ideias/:id` serve à ideia publicada e ao
  rascunho, então ela própria informa a seção depois de carregar, por um sinal em
  `core/navigation.ts`.
- No menu, `aria-current` vale `page` na própria tela e `true` nas telas dentro da seção.
- `scrollbar-gutter: stable` no `<html>` evita o deslocamento quando a barra de rolagem some.

**Justificativa**: o título da ideia só é conhecido pela página dela. Com a faixa na página, o título
não precisa passar por um serviço. O teste E2E do SC-202 garante que a faixa não muda de lugar.

O caminho de navegação é um `<nav aria-label="Você está em">` com links e separadores, como no
modelo, sem lista. Uma lista ali aumentaria a contagem de itens que os testes do catálogo fazem.

**Alternativas consideradas**:

- **Faixa no componente raiz, com o título vindo das rotas**: o título da ideia e a ação de cada tela
  exigiriam um serviço só para isso.
- **Endereço próprio para o rascunho**: mudaria endereços existentes, inclusive os dos e-mails.

## R205. Menu do celular (FR-210, D-05)

**Decisão**: há **um só** bloco com os itens, o nome e "Sair". Até 760 px, ele fica escondido por CSS e
aparece logo abaixo do botão "Menu" (`aria-expanded`, `aria-controls`), empurrando o conteúdo. Acima
disso, está sempre à vista, e o botão some. Fecha ao escolher um item, ao acionar o botão e com Esc,
que devolve o foco ao botão.

**Justificativa**: um bloco só evita navegação duplicada, inclusive ao girar o aparelho. Como ele
empurra o conteúdo em vez de cobri-lo, não é preciso prender o foco, e a ordem do Tab segue a da tela.

**Alternativas consideradas**: gaveta lateral ou menu sobreposto, que exigem prender o foco e cobrir a
página; dois menus, um por largura, que duplicam os links para o leitor de tela.

## R206. Ordem de leitura na página da ideia (FR-213, FR-220, D-21)

**Decisão**: a ordem no HTML é a mesma nas duas larguras: descrição, votação (ou "Próximo passo", no
rascunho), anexos, Decisão da Gestão, Curadoria, IA e discussão. No computador, a grade do CSS põe a
votação na coluna da esquerda, no alto, ao lado da descrição. As linhas da grade são `auto 1fr`, para
que uma votação alta não abra um vão entre a descrição e os anexos.

**Consequência**: no celular, a leitura e o foco seguem exatamente a tela. No computador, o foco
também: a descrição não tem nada acionável, então o Tab vai do caminho de navegação para a votação e
daí para os anexos. O leitor de tela, porém, lê a descrição antes da votação, que está ao lado dela.
As duas começam na mesma altura, e ler primeiro a ideia é a ordem que faz sentido para votar.

**Confirmação**: o responsável pelo produto confirmou esta ordem em 2026-12-26, depois do plano. Não há
nada pendente sobre ela para a etapa E4.

**Alternativas consideradas**:

- **Votação primeiro no HTML e `order` no celular, como no modelo**: a ordem do foco ficaria
  diferente da visual no celular. Contraria o FR-220.
- **Dois lugares no HTML, conforme a largura**: ao girar o aparelho, a votação seria recriada, e uma
  nota em envio se perderia.
- **Votação na coluna da direita**: a ordem ficaria igual em qualquer interpretação, mas a disposição
  deixaria de seguir o modelo aprovado. Descartada com a confirmação acima.

Nas telas de cadastro e de privacidade, a lateral vem primeiro no HTML e na tela, nas duas larguras.

## R207. Janelas (FR-218, D-38, D-59)

**Decisão**: extrair da `ConfirmDialog` atual o que é comum (fundo, foco preso, Esc, devolução do foco)
para `shared/modal/`. A confirmação e a janela de anexo usam essa base. A confirmação ganha um texto
opcional para o botão de desistir.

- Publicar e excluir rascunho passam a usar a `ConfirmDialog`. O erro do servidor aparece dentro dela,
  como nas demais.
- "Cancelar", no cadastro, só pergunta se título ou descrição diferem do último texto salvo ou se há
  arquivo a enviar. O botão de desistir ali é "Continuar editando", pois dois "Cancelar" confundiriam.

**Justificativa**: o comportamento atual já é testado e segue o padrão da WAI-ARIA. Reaproveitá-lo
mantém esses testes.

**Alternativa considerada**: o `<dialog>` nativo, usado no modelo. Exigiria trocar uma solução que
funciona e está testada, sem ganho para quem usa.

## R208. Anexos (FR-214, D-28 a D-30)

**Decisão**: a linha do anexo tem quadrado, nome, tamanho e "Baixar". O quadrado é um botão só para
imagem e vídeo; no PDF, é um desenho sem foco.

- A janela usa `<img>` ou `<video controls>`, com o mesmo `download_url`. O vídeo não toca sozinho e só
  carrega o começo (`preload="metadata"`).
- Ordem dentro da janela: título, "Fechar", conteúdo, "Baixar". O vídeo fica no meio de propósito: os
  seus controles recebem vários Tabs, e a prisão do foco age no primeiro e no último elemento.
- Se o navegador não conseguir mostrar (evento `error`), a janela avisa e mantém "Baixar".

**Justificativa**: os cabeçalhos da spec 001 (`attachment`, `nosniff`, CSP com `sandbox`) valem para
quem abre o endereço, não para uma imagem ou um vídeo embutido na página; hoje a imagem já é mostrada
assim. A entrega já aceita `Range`, de que o vídeo precisa. O backend não muda.

**Limite conhecido**: não há miniatura no servidor. O quadrado carrega a imagem inteira, como a página
faz hoje, só quando ela se aproxima da tela (`loading="lazy"`). Criar miniaturas mudaria a API.

## R209. Cartões, números e listas (FR-212, FR-216, FR-217)

**Decisão**:

- **Cartão clicável** (D-15): só o título é link, e a sua área é estendida ao cartão por CSS. O leitor
  de tela ouve o título, e não o cartão todo.
- **Nota** (D-16): o selo visível é ignorado pelo leitor de tela, que ouve "Nota 4,7 de 5".
- **Estrelas de leitura**: `★` recortadas sobre `☆`, conforme a média, para que a forma mude e não só a
  cor. Escondidas do leitor de tela, pois o número já está ao lado.
- **Votos e contagens**: uma função em `core/format.ts` cuida do singular e do ponto de milhar.
- **Status em barras** (D-47): `<dl>` com o número ao lado. **Ranking** (D-48): `<ol>` que continua a
  numeração da página, com `role="list"`, porque sem os marcadores alguns leitores deixam de anunciar
  a lista.
- **Listas longas**: páginas e "Mostrando N de M" continuam.

## R210. Verificações automáticas (SC-201 a SC-207)

**Decisão**: concentrar as verificações no ponto que as jornadas já usam, `e2e/a11y.ts`. Cada chamada
passa a conferir a tela aberta:

1. axe em 1280 e em 320 px;
2. ausência de rolagem horizontal da página em 320, 640 (equivale a 1280 px com 200%), 768 e 1280 px;
3. área de toque de 44 por 44 px em 320 px.

O painel de emergência usa só o axe, como hoje, porque está fora do escopo.

Um arquivo novo, `layout.spec.ts`, confere a posição do cabeçalho e da faixa em todas as telas, o menu
do celular e a ausência de pedidos a outros endereços. Outro, `keyboard-mobile.spec.ts`, refaz as
jornadas por teclado na largura de celular.

**Justificativa**: toda tela e todo estado já cobertos ganham as novas verificações sem repetir as
jornadas. A comparação com o modelo é visual e cabe ao responsável (SC-210).

**Alternativas consideradas**:

- **Rodar todas as jornadas também num celular simulado**: dobraria o tempo, e algumas mexem nos
  perfis de usuários compartilhados.
- **Comparação automática de imagens com o modelo**: os dados e os textos são diferentes por decisão;
  toda comparação falharia.

## R211. Rolagem ao trocar de tela (SC-202, D-93)

**Decisão**: ativar a restauração de rolagem do roteador do Angular
(`scrollPositionRestoration: 'enabled'`). O foco no conteúdo, ao trocar de tela, deixa de mover a
página. O atalho "Pular para o conteúdo" continua movendo.

**Justificativa**: hoje a posição depende de onde a tela anterior estava rolada, e o cabeçalho pode
ficar escondido. O topo só é igual em todas as telas se cada uma abrir no alto.

## R212. Imagem da castanha

**Decisão**: converter `modelo/castanha.png` (461 por 700 px, 230 KB) para WebP com transparência
(17 KB) e servir de `public/images/castanha-v1.webp`. É decorativa: `alt=""`, com o nome "Castanha" em
texto ao lado.

**Justificativa**: o nginx guarda imagens por um ano em cache. A versão no nome permite trocá-la
depois.

## Resumo das dependências novas (Princípio VI)

Nenhuma. A letra e a imagem são arquivos do repositório.
