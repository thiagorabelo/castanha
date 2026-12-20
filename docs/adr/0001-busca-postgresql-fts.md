# 0001 — Busca textual com o full-text search do PostgreSQL

- **Situação**: aceita
- **Data**: 2026-12-17
- **Referências**: FR-051, FR-060, SC-009; research R1

## Contexto

O catálogo precisa de busca por título e descrição que ignore maiúsculas, minúsculas e acentos e que
relacione singular e plural, para até 5.000 ideias, respondendo em menos de 2 segundos (SC-009). A
busca não pode revelar o autor de uma ideia em votação. O solicitante pediu que se usasse o
full-text search nativo do PostgreSQL, sem Elasticsearch.

## Decisão

- Uma configuração de busca própria, `pt_unaccent` (`unaccent` seguido do stemmer de português),
  criada por migração.
- A terminação "-ões", com ou sem acento, vira "-ao" antes da indexação e da consulta, por uma única
  função (`fold_plural`), porque sem acento o stemmer não relaciona "inovacao" a "inovacoes".
- Uma coluna `search_vector` gerada pelo banco (título com peso A, descrição com peso B), com índice
  GIN. Não há trigger nem código em `save()`.
- A consulta trata cada palavra como prefixo, une as palavras por AND e vai ao banco como parâmetro.
  Uma consulta que se reduz a vazio (só stopwords) não devolve nada.
- A busca é só um filtro: a ordem continua a escolhida pela pessoa (avaliação ou data).
- O índice contém **apenas** título e descrição. Nome do autor, comentários e anexos ficam de fora.

O código está em `backend/apps/ideas/search.py` e na migração que cria `pt_unaccent`.

## Consequências

- Nenhum serviço novo para operar ou sincronizar; o índice muda na mesma transação que a ideia.
- Com 5.000 ideias, a consulta pelo índice leva milissegundos (`tests/performance`).
- Buscar o nome de alguém não acha as ideias dessa pessoa, o que protege o anonimato.
- Limites aceitos: não acha trechos no meio de palavras ("ção" não acha "inovação") nem outros
  plurais irregulares ("pão" e "pães"). `pg_trgm` pode ser acrescentado depois sem serviço novo.
- Os pesos A e B já permitem ordenar por relevância no futuro sem nova migração.

## Alternativas consideradas

- **Elasticsearch ou OpenSearch**: recusado pelo solicitante; seria mais um serviço, desproporcional
  a 5.000 documentos.
- **`ILIKE` com `unaccent`**: não usa índice nem faz stemming.
- **`pg_trgm` como mecanismo principal**: bom para erros de digitação, mas sem stemming e com falsos
  positivos.
- **`websearch_to_tsquery`**: aceita a sintaxe de quem busca, mas não faz busca por prefixo.
