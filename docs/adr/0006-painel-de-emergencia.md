# 0006 — Painel de emergência da TI com o Django admin

- **Situação**: substituída em parte pela [0008](0008-saida-encerra-sessao-keycloak.md) (o destino do
  "Sair")
- **Data**: 2026-12-18
- **Referências**: Princípio III da constituição; FR-005, FR-007, FR-089, FR-102, FR-103, FR-107,
  FR-110; research R11, R14

## Contexto

A TI precisa corrigir o que as telas não preveem: retirar dados pessoais de um texto, desativar uma
conta de setor, atender a um pedido de eliminação, liberar um e-mail. Esse acesso vê tudo, inclusive
o autor das ideias em votação, então precisa ser restrito, sem atalho para conceder a si mesmo e com
registro de cada alteração.

## Decisão

- O painel é o **Django admin** em `/admin/`, com um `AdminSite` próprio
  (`backend/config/admin_site.py`).
- **Acesso pela configuração**: `EMERGENCY_ADMIN_USERS` lista os e-mails autorizados (vazia por
  padrão). O acesso é calculado a cada pedido a partir dela e de `is_active`; não há campo no banco
  que o conceda. Laboratório e Gestão não dão acesso.
- **Login só pelo OIDC** (ADR 0002): sem formulário de senha e sem troca de senha. "Sair" leva a
  `/saida`.
- **Registro**: o `LogEntry` do Django grava quem, o quê e quando, também em lote, e aparece somente
  para leitura. O `__str__` dos modelos traz só tipo e id, para o registro não guardar nomes nem
  títulos.
- **Proteções**: `User` não pode ser excluído; `oidc_sub`, `username`, `email` e `full_name` são
  somente leitura; `RoleGrant` é somente leitura; em `StatusChange` e `ModerationAction`, só a
  justificativa é editável; ideias publicadas e comentários não podem ser excluídos (os textos podem
  ser editados e os anexos excluídos).
- **Exceções que passam pelos serviços**: votos (para manter média e contagem) e perfis (para gravar
  `RoleGrant` e proteger o último membro ativo do Laboratório).
- **Ações**: "Eliminar dados pessoais" (FR-102) e "Liberar e-mail" (FR-110), sempre com página de
  confirmação, lembretes e registro sem os valores antigos.
- Uma faixa fixa avisa que o painel não envia e-mails nem aplica as regras de negócio das telas.

## Consequências

- Nenhuma tela ou dependência nova (Princípio VI).
- Retirar alguém da configuração tira o acesso assim que a configuração é aplicada.
- Quem usa o painel continua anônimo para a API: a TI do painel não vota e não vê o autor nas telas
  comuns.
- O procedimento de uso está em [docs/incidentes.md](../incidentes.md).

## Alternativas consideradas

- **`is_staff` ou `is_superuser` no banco**: quem está no painel poderia autorizar outras pessoas.
- **Papel no Keycloak**: dependeria da administração do realm e não serviria ao Google.
- **`django-auditlog` ou `django-simple-history`**: guardam valores anteriores (que podem ser dados
  pessoais) e são dependências novas.
- **Acesso direto por SQL**: sem registro das alterações.
