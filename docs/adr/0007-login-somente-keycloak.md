# 0007 — Login somente pelo Keycloak do TRE-PI

- **Situação**: substituída em parte pela [0009](0009-padrao-keycloak-tre-pi.md) (a condição
  de implantação sobre o e-mail editável virou risco aceito)
- **Data**: 2026-12-21
- **Substitui**: em parte a [0002](0002-sessao-oidc-backend.md) (a escolha do provedor por ambiente)
- **Referências**: FR-001, FR-009, FR-100, FR-108, FR-109; research R2

## Contexto

A ADR 0002 deixou o provedor de login configurável por ambiente (`OIDC_PROVIDER=keycloak|google`),
porque o tribunal ainda não tinha decidido entre o Keycloak (realm TRE-PI) e o Google Workspace.

O próximo trabalho muda a saída: "Sair" deve encerrar também a sessão no provedor, para que um
computador compartilhado não fique com a conta institucional aberta. O Keycloak oferece isso pelo
*RP-Initiated Logout* do OIDC (`end_session_endpoint`). O Google não oferece nenhuma forma de um
aplicativo encerrar a sessão da conta Google da pessoa: com ele, a saída continuaria parcial.

Ainda não há usuários reais, então a troca é livre (FR-108).

## Decisão

- O catálogo usa **somente o Keycloak** (realm TRE-PI) como provedor de login. O Google Workspace
  deixa de ser uma opção.
- A variável `OIDC_PROVIDER` deixa de existir. Os endereços do Keycloak (`OIDC_ISSUER`,
  `OIDC_OP_*`), as credenciais e `OIDC_ALLOWED_DOMAINS` continuam obrigatórios: sem eles, a aplicação
  não inicia.
- O campo `login_provider` sai de `GET /config`. Os textos de entrada, de saída e da página de
  privacidade passam a ser fixos e citam o login único do TRE-PI.
- Saem as regras próprias do Google: endereços fixos, conferência de `hd`, exigência de
  `email_verified` e `prompt=select_account`. As regras do Keycloak continuam como estão: domínio
  do e-mail conferido, `email_verified` não exigido, `prompt=login` em "Entrar com outra conta".
- Continuam valendo da ADR 0002: cliente OIDC *confidential* no backend, sessão do Django,
  identificação só pelo `sub`, recusa de e-mail já cadastrado com outro `sub`, sessão de no máximo
  8 horas e registro das recusas de domínio.
- A saída **ainda** encerra só a sessão do catálogo. A mudança da saída fica para o próximo
  trabalho, com sua própria decisão; esta ADR só remove o que a impedia.

## Consequências

- Um só caminho de login, um módulo `oidc.py` menor e menos testes e textos condicionais.
- O encerramento da sessão no provedor ao sair passa a ser possível para todos os usuários.
- Some o limite aceito na ADR 0002: o Google "Interno" barrava contas de fora antes de chegarem ao
  catálogo, sem registro. Com o Keycloak, toda conta de fora que se autentica chega ao catálogo e é
  registrada (FR-107).
- A página de privacidade deixa de citar uma empresa externa na entrada.
- O catálogo passa a depender da disponibilidade do Keycloak do TRE-PI, sem alternativa pronta. Uma
  volta ao Google, ou outro provedor, exigiria nova decisão e, havendo usuários, a migração do
  `oidc_sub` (fora do MVP).
- A condição de implantação "escolha do serviço de login" fica cumprida. Continua pendente a
  confirmação de que ninguém consegue alterar o próprio e-mail no realm.

## Alternativas consideradas

- **Manter os dois provedores e encerrar a sessão só com o Keycloak**: a saída teria comportamento
  diferente conforme a instalação, e a orientação ao usuário dependeria da configuração. Mantém
  código e testes para um provedor que não atende ao requisito.
- **Com o Google, apenas sair do catálogo e orientar a sair da conta**: é o comportamento atual, que
  o próximo trabalho quer eliminar.
- **Redirecionar para a saída geral do Google**: encerraria todas as contas Google do navegador,
  inclusive pessoais, e não faz parte do OIDC; é uma URL não documentada para esse uso.
- **Manter `login_provider` em `GET /config` com o valor fixo `KEYCLOAK`**: um campo que não varia
  não informa nada ao frontend (Princípio VI).
