# 0004 — Política de anonimato do autor em um só lugar

- **Situação**: aceita
- **Data**: 2026-12-17
- **Referências**: Princípio III da constituição; FR-041, FR-042, FR-060, FR-061, FR-085, SC-006;
  research R7, R12

## Contexto

Enquanto a votação está aberta, ninguém além do próprio autor e do Laboratório de Inovação pode
saber quem escreveu a ideia, nem por um campo, nem por inferência (um id, uma flag, um e-mail, a
busca). O autor aparece em muitas rotas, e-mails e telas, e um único vazamento quebra a avaliação
imparcial.

## Decisão

- Uma única função decide: `can_see_author(user, idea)`, verdadeira para o próprio autor, para o
  Laboratório e quando `author_revealed` é verdadeiro. `author_revealed` nunca volta a falso.
- Nenhum schema expõe o autor diretamente: o campo `author: AuthorOut | None` é resolvido pela
  política com o usuário do pedido. A mesma regra decide o nome original dos anexos e quem vê a
  avaliação da IA, e vale para o contexto dos e-mails.
- Nada permite inferir o autor: o JSON não leva `author_id`; `editable` e
  `vote_block_reason="AUTHOR"` só vão ao próprio autor; os comentários do autor não têm selo; o
  índice de busca não contém o autor (ADR 0001).
- O painel de emergência é a única leitura fora da política (ADR 0006). Ter acesso a ele não muda o
  que a pessoa vê na API.
- Uma suíte própria, `backend/tests/anonymity/`, cria um autor com nome, login, e-mail e `sub`
  únicos e procura esses textos em toda resposta e todo e-mail recebidos por quem não pode vê-los.
  Um teste de cobertura falha se alguma rota do OpenAPI não for exercitada por essa suíte.

## Consequências

- A revisão exigida pela constituição se resume a conferir a política, os *resolvers* e a suíte.
- Uma rota nova não entra sem teste de anonimato (`tests/anonymity/test_route_coverage.py`).
- O que o autor escreve no título, na descrição ou nos anexos, e os metadados de vídeo, ficam sob a
  responsabilidade dele; as telas o avisam sem exigir clique.

## Alternativas consideradas

- **Regras em cada *serializer***: espalharia a decisão e tornaria a revisão impraticável.
- **Omitir o campo `author` quando escondido**: a ausência do campo já diria algo; o campo vem sempre,
  com `null`.
