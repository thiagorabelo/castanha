# 0002 — Login OIDC no backend, com um provedor configurável por ambiente

- **Situação**: substituída em parte pela [0007](0007-login-somente-keycloak.md) (provedor
  configurável: o login passou a ser só pelo Keycloak) e pela
  [0008](0008-saida-encerra-sessao-keycloak.md) (a saída encerra também a sessão do Keycloak)
- **Data**: 2026-12-17, atualizada em 2026-12-18 (provedor configurável)
- **Referências**: FR-001, FR-002, FR-009, FR-107 a FR-110; research R2

## Contexto

Só servidores do TRE-PI podem entrar, com a conta institucional, sem cadastro nem senha locais. O
tribunal ainda não decidiu se o login de produção será o Keycloak (realm TRE-PI) ou o Google
Workspace. A sessão dura no máximo 8 horas, e sair encerra só o catálogo.

## Decisão

- O backend Django é um cliente OIDC *confidential* (Authorization Code Flow), com
  `mozilla-django-oidc`. Depois do login, a sessão é do Django: cookie `HttpOnly`, `Secure`,
  `SameSite=Lax` e proteção CSRF. O Angular é servido na mesma origem e não manipula tokens.
- **Um único provedor por ambiente**, escolhido por `OIDC_PROVIDER=keycloak|google`. As diferenças
  ficam em `backend/apps/accounts/oidc.py`:
  - Keycloak: endereços configuráveis (`OIDC_ISSUER`, `OIDC_OP_*`) e domínio do e-mail conferido.
  - Google: endereços fixos no código, `hd` **e** domínio do e-mail conferidos, `email_verified`
    exigido.
- `OIDC_ALLOWED_DOMAINS` é obrigatório. Sem ele, ou sem `OIDC_PROVIDER` válido, a aplicação não inicia.
- A pessoa é reconhecida **só** pelo `sub` (`oidc_sub`), nunca pelo e-mail. Um e-mail já cadastrado
  com outro `sub` é recusado (`motivo=cadastro`), e a TI resolve pelo painel (ADR 0006).
- A sessão expira numa data fixa (`SESSION_MAX_HOURS`, padrão 8), que o uso não prolonga.
  `is_active` é conferido a cada pedido.
- "Sair" (`POST /oidc/logout/`) encerra só a sessão do catálogo e leva a `/saida`, que avisa que a
  conta institucional continua aberta.
- Recusas de domínio ficam em `AccessRefusal` (e-mail, data e hora), apagadas após
  `ACCESS_REFUSAL_RETENTION_DAYS`.

## Consequências

- Nenhum token no navegador: menos superfície para XSS. Nenhuma validação de JWT por chamada.
- Trocar de provedor é livre enquanto não há usuários reais. Depois, exige migrar o `oidc_sub`,
  fora do MVP (FR-108).
- Com o Google "Interno", as contas de fora são barradas pelo próprio Google e não são registradas
  pelo catálogo; a TI aceita esse limite antes da implantação.
- Os perfis Laboratório e Gestão ficam no banco do catálogo e são lidos a cada pedido, então a
  revogação vale a partir da próxima ação.
- Só se concede perfil a quem já entrou ao menos uma vez.

## Alternativas consideradas

- **SPA com PKCE e API com bearer JWT**: expõe tokens ao JavaScript e exige renovação no frontend.
- **`django-allauth`**: aceita vários provedores e cadastro local, mais que o necessário.
- **Os dois provedores ativos juntos**: a mesma pessoa poderia ter dois usuários e votar duas vezes.
- **Reconhecer a pessoa pelo e-mail**: um e-mail reaproveitado herdaria a conta de outra pessoa.
- **Encerrar também a sessão do provedor**: fecharia outros sistemas do tribunal.
