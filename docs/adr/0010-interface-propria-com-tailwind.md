# 0010 — Interface própria, com o tema no Tailwind

- **Situação**: aceita
- **Data**: 2026-12-27
- **Referências**: spec 002 (FR-203, FR-206, FR-221 a FR-225, SC-207); decisões R201 a R204, R207 e
  R212 de [research.md](../../specs/002-redesign-interface/research.md); Princípios IV e VI da
  constituição

## Contexto

O Laboratório aprovou um modelo visual para o Castanha (o "Modelo G"). Ele é uma referência, não
código do produto: usa a letra pelo Google Fonts, tem classes próprias e alguns tons abaixo do
contraste exigido pelo eMAG.

O frontend já usa Angular e Tailwind, com poucas classes comuns (`.button`, `.field`, `.notice`). A
diretriz do solicitante é mantê-los, sem biblioteca de componentes nova, e não depender da internet.

## Decisão

1. **A aparência fica em variáveis do tema do Tailwind**, em `frontend/src/styles.css`, com nomes pelo
   uso (`brand`, `accent`, `surface`). Nenhum componente escreve cor em hexadecimal nem usa a paleta
   padrão do Tailwind. As telas ainda não refeitas deixam de usá-la, cada uma na sua etapa.
2. **As classes comuns mantêm o nome** e recebem a aparência nova. Assim, todas as telas mudam juntas.
3. **Os componentes são próprios**, em `frontend/src/app/shared/`: faixa de título, selos, estrelas,
   barra de etapas, cartão e janela.
4. **A letra e a imagem são servidas pela aplicação.** Da Nunito entra um só arquivo variável, do
   conjunto latino (40 KB), com a licença SIL OFL em `frontend/public/fonts/OFL.txt`. A castanha é um
   WebP de 17 KB, com a versão no nome.
5. **As cores do modelo valem, com ajuste onde falta contraste.** Bordas de campos e estrelas vazadas
   passam a `#6f8079`. O foco é um anel duplo, laranja e escuro: em cada fundo, uma das duas cores
   passa de 3:1. Um teste E2E lê as variáveis e confere os pares.

## Consequências

- Nenhuma dependência nova, e nenhum pedido a outro endereço. Um teste E2E confere isso.
- Mudar uma cor é mudar uma linha, e o teste de contraste acusa um tom inadequado.
- Foco, teclado e papéis ARIA dos componentes são responsabilidade do projeto, cobertos por testes e
  pelo axe.
- Sem o arquivo da letra, os textos usam a letra do sistema e continuam legíveis.
- Atualizar a letra é manual: baixar o arquivo do pacote `@fontsource-variable/nunito` e trocá-lo.

## Alternativas consideradas

- **Biblioteca de componentes**: vedada pela diretriz, e o visual aprovado exigiria refazer quase todos
  os estilos dela.
- **Copiar o CSS do modelo**: criaria uma segunda linguagem de estilos ao lado do Tailwind.
- **Google Fonts**: envia o endereço de rede do servidor a terceiros e depende da internet.
- **Pacote npm da letra como dependência**: traz 12 arquivos, dos quais só um seria usado.
- **Letra do sistema**: não segue o modelo aprovado.
