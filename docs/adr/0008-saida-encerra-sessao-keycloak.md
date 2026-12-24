# 0008 — A saída encerra também a sessão do Keycloak

- **Situação**: aceita
- **Data**: 2026-12-21
- **Substitui**: em parte a [0002](0002-sessao-oidc-backend.md) (a saída encerrava só o sistema) e a
  [0006](0006-painel-de-emergencia.md) (o "Sair" do painel levava a `/saida`)
- **Referências**: Princípios IV e V da constituição; FR-009, FR-104; research R2, R11, R14

## Contexto

"Sair" encerrava só a sessão do Django. A sessão do Keycloak continuava aberta, e a entrada seguinte
não pedia senha. Em computador compartilhado, a pessoa seguinte podia entrar com a conta da anterior.
A tela de saída avisava disso, mas dependia de cada um seguir a orientação.

A ADR 0002 rejeitou encerrar a sessão do provedor porque isso fecha outros sistemas do tribunal. A
ADR 0007 deixou o Keycloak como único provedor, e ele aceita o pedido de saída de um aplicativo
(*RP-Initiated Logout*).

## Decisão

- "Sair" abre `/sair`, uma tela do Castanha que avisa que a saída encerra também a conta institucional
  e as sessões em outros sistemas, com "Confirmar" e "Cancelar". Nada é encerrado antes da
  confirmação.
- "Confirmar" envia `POST /oidc/logout/`. O Django encerra a própria sessão e redireciona ao
  `end_session_endpoint` (`OIDC_OP_END_SESSION_ENDPOINT`, obrigatório), com `client_id`,
  `id_token_hint` e `post_logout_redirect_uri={APP_BASE_URL}/?saiu=1`.
- O ID token fica na sessão do servidor, só para esse uso. O JavaScript nunca o recebe.
- `/` passa a ser uma página inicial pública, que mostra "Você saiu" a quem chega pela saída. O
  catálogo passa a `/ideias`, e `/saida` deixa de existir.
- O "Sair" do painel de emergência leva à mesma tela `/sair`.

## Consequências

- Depois de sair, a entrada seguinte pede senha.
- Sair fecha também os outros sistemas que usam o login único. Os que não recebem o aviso do Keycloak
  podem manter a própria sessão até ela expirar.
- Sem o ID token (sessão já expirada), ou se ele for de outra sessão do Keycloak, o próprio Keycloak
  pede a confirmação. Isso é aceito.
- Com o Keycloak fora do ar, a sessão do Castanha termina, mas a da conta institucional pode continuar.
- O endereço de volta precisa estar cadastrado no cliente do Keycloak exatamente como
  `{APP_BASE_URL}/?saiu=1`; senão, a saída termina num erro do Keycloak.
- O ID token traz nome e e-mail e passa pelo navegador no redirecionamento da saída. As sessões
  expiradas, que o guardam, são apagadas pelo *job* diário de retenção.

## Alternativas consideradas

- **Encerrar só o sistema e orientar a pessoa**: era o comportamento anterior e não protegia o
  computador compartilhado.
- **Sair sem a tela de confirmação**: a pessoa perderia as sessões em outros sistemas sem aviso.
- **Usar só a confirmação do Keycloak, sem `id_token_hint`**: a tela dele não explica o efeito nos
  outros sistemas nem permite cancelar e voltar.
- **Oferecer as duas saídas**: mais uma escolha em cada saída, e a opção errada deixaria a conta aberta.
