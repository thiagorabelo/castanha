# Registros de decisão de arquitetura (ADRs)

Cada ADR registra uma decisão que afeta a estrutura do Catálogo de Ideias, por que ela foi tomada e o
que foi deixado de lado. A análise completa de cada uma está em
[research.md](../../specs/001-catalogo-ideias-mvp/research.md), citado em cada registro.

| Nº | Decisão | Situação |
|----|---------|----------|
| [0001](0001-busca-postgresql-fts.md) | Busca textual com o full-text search do PostgreSQL | Aceita |
| [0002](0002-sessao-oidc-backend.md) | Login OIDC no backend, com um provedor configurável por ambiente | Substituída em parte por 0007 e 0008 |
| [0003](0003-entrega-de-anexos-pelo-backend.md) | Anexos limpos no recebimento e entregues só pelo backend | Aceita |
| [0004](0004-politica-de-anonimato.md) | Política de anonimato do autor em um só lugar | Aceita |
| [0005](0005-agno-litellm.md) | Agno como camada de acesso à IA, ligado só ao LiteLLM | Aceita |
| [0006](0006-painel-de-emergencia.md) | Painel de emergência da TI com o Django admin | Substituída por 0011 |
| [0007](0007-login-somente-keycloak.md) | Login somente pelo Keycloak do TRE-PI | Substituída em parte por 0009 |
| [0008](0008-saida-encerra-sessao-keycloak.md) | A saída encerra também a sessão do Keycloak | Aceita |
| [0009](0009-padrao-keycloak-tre-pi.md) | O cliente do Castanha segue o padrão do Keycloak do TRE-PI | Aceita |
| [0010](0010-interface-propria-com-tailwind.md) | Interface própria, com o tema no Tailwind | Aceita |
| [0011](0011-admin-do-laboratorio.md) | Admin do Laboratório, com o prompt da IA editável | Aceita |

Para uma nova decisão, copie a estrutura de um ADR existente (Contexto, Decisão, Consequências,
Alternativas consideradas), use o próximo número e acrescente uma linha nesta tabela. Um ADR aceito
não é reescrito: se a decisão mudar, um novo ADR o substitui, e a situação do antigo passa a
"Substituída por 000N".
