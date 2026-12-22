# Research: Catálogo de Ideias de Inovação do TRE-PI — MVP

**Feature**: `001-catalogo-ideias-mvp` | **Data**: 2026-12-17, atualizado em 2026-12-18 (R11–R14) | **Plano**: [plan.md](./plan.md)

Este documento resolve as incógnitas do Contexto Técnico do plano. Cada decisão segue o formato
Decisão / Justificativa / Alternativas consideradas. As versões das tecnologias vêm das
Restrições Técnicas da constituição e não são rediscutidas aqui.

---

## R1. Busca por texto no catálogo (FR-051, SC-009)

**Decisão**: full-text search nativo do PostgreSQL 18, sem Elasticsearch nem outro serviço de
busca (decisão do solicitante em 2026-12-17).

- **Configuração de busca própria** `pt_unaccent`, criada por migração:
  ```sql
  CREATE EXTENSION IF NOT EXISTS unaccent;
  CREATE TEXT SEARCH CONFIGURATION pt_unaccent (COPY = portuguese);
  ALTER TEXT SEARCH CONFIGURATION pt_unaccent
    ALTER MAPPING FOR hword, hword_part, word WITH unaccent, portuguese_stem;
  ```
  O `unaccent` roda antes do stemmer de português, no documento e na consulta.
- **Plural em "-ões"**: sem acento, o stemmer não relaciona "-ao" e "-oes" ("inovacao" vira `inovaca`,
  e "inovacoes", `inovaco`). Por isso, antes da configuração, a terminação "-ões" (com ou sem acento)
  é trocada por "-ao", no documento e na consulta, por uma única função (`fold_plural`, em
  `ideas/search.py`): `regexp_replace(texto, '[oóôõOÓÔÕ][eE][sS]\M', 'ao', 'g')`. Com isso,
  "inovacao", "Inovação" e "INOVAÇÕES" caem no mesmo lexema. Isso atende ao requisito de ignorar
  maiúsculas, minúsculas e acentos.
- **Coluna gerada e indexada** em `Idea`:
  `search_vector = setweight(to_tsvector('pt_unaccent', coalesce(fold_plural(title),'')), 'A') ||
  setweight(to_tsvector('pt_unaccent', coalesce(fold_plural(description),'')), 'B')`.
  Ela é declarada no Django como `GeneratedField(..., output_field=SearchVectorField(),
  db_persist=True)` e tem um índice `GinIndex`. `to_tsvector(regconfig, text)` é `IMMUTABLE`,
  então pode ser usado numa coluna gerada. O banco mantém o vetor sozinho, sem trigger nem
  código em `save()`.
  - *Plano B*: se o compilador de expressões do Django recusar o `SearchVector` dentro de
    `GeneratedField`, a coluna é criada por `RunSQL` (`ADD COLUMN ... GENERATED ALWAYS AS (...)
    STORED`) e mapeada como `SearchVectorField(editable=False)`. Um teste de migração cobre esse
    ponto.
- **Consulta**: o texto do usuário é normalizado no backend. Ele é dividido em palavras, os
  caracteres especiais do `tsquery` são descartados e cada palavra vira um prefixo (`termo:*`),
  com as palavras unidas por AND. Depois ele é aplicado com
  `to_tsquery('pt_unaccent', ...)`, com `fold_plural` em cada palavra antes do `:*`, e
  `search_vector @@ query`. Usar prefixo permite achar "inovação" ao digitar "inova". A entrada nunca é interpolada em SQL; ela vai como parâmetro.
  - Se a consulta virar vazia (por exemplo, só stopwords como "de"), o resultado é vazio e a
    tela informa que nada foi encontrado.
- **Ordenação**: a busca é só um filtro. A ordem continua sendo a escolhida pelo usuário
  (avaliação ou data de publicação, FR-052). Ordenar por relevância (`ts_rank`) não está na
  spec e fica fora do MVP (YAGNI). Os pesos A/B já preparam esse uso futuro sem migração.
- **Anonimato**: o vetor contém **apenas** título e descrição. Nome do autor, comentários e
  nomes de anexos nunca entram no índice. Assim, buscar o nome de alguém não pode revelar a
  autoria de uma ideia "Em avaliação" (FR-060, SC-006). Um teste de anonimato verifica isso.

**Justificativa**:

- Atende a SC-009 com folga: com 5.000 ideias (no máximo cerca de 10 mil caracteres cada), uma
  consulta GIN leva milissegundos.
- Não acrescenta nenhum serviço novo (Princípio VI). O índice é atualizado na mesma transação
  que grava a ideia, então nunca há resultado desatualizado nem fila de sincronização.
- Stemming em português ("ideias" acha "ideia") e insensibilidade a acentos vêm do próprio
  PostgreSQL.

**Limitação aceita**: a busca encontra palavras (e prefixos de palavras), não trechos no meio
de uma palavra. Por exemplo, "ção" não acha "inovação". Para um catálogo de ideias isso é o
comportamento esperado de "contém o termo" (cenário 1 da US4). Se for preciso, `pg_trgm` pode
ser acrescentado depois, também sem serviço novo.

Outros plurais irregulares também não são relacionados ao singular ("pão" e "pães", "fácil" e
"fáceis", "nível" e "níveis"). Uma palavra ainda incompleta no meio do plural ("inovaçõe") também não
acha o singular.

**Alternativas consideradas**:

- *Indexar também o radical da palavra com acento* (configuração `portuguese`): não resolve. "gestão" e
  "gestões" têm radicais diferentes mesmo com acento, e a busca sem acento continuaria sem achar o plural.
- *Elasticsearch/OpenSearch*: descartado pelo solicitante. Também seria um serviço a mais para
  operar e sincronizar, desproporcional a 5.000 documentos.
- *`icontains` + `unaccent` (`ILIKE '%termo%'`)*: é simples, mas não usa índice (varredura
  completa), não faz stemming e escala mal. Seria aceitável para 5.000 linhas, mas o FTS custa
  praticamente o mesmo e é melhor.
- *`pg_trgm` como mecanismo principal*: é bom para trechos e erros de digitação, mas não faz
  stemming em português e gera falsos positivos. Fica como complemento futuro.
- *Trigger `tsvector_update_trigger`*: funciona, mas a coluna gerada é declarativa e dispensa
  código de trigger.
- *`websearch_to_tsquery`*: aceita sintaxe de usuário (aspas, `-`), mas não faz busca por
  prefixo. A busca por prefixo é mais útil a quem digita o começo de uma palavra.

---

## R2. Autenticação OIDC com o Keycloak do TRE-PI (FR-001, FR-002, FR-009, FR-107 a FR-110)

> Revisado em 2026-12-21 ([ADR 0007](../../docs/adr/0007-login-somente-keycloak.md)): o provedor
> deixou de ser configurável. A versão anterior aceitava também o Google Workspace, escolhido por
> `OIDC_PROVIDER=keycloak|google`; o Google saiu porque não permite encerrar a sessão da conta ao
> sair do catálogo, o que a nova saída exige.
>
> Revisado de novo em 2026-12-21: "Sair" passa a encerrar também a sessão do Keycloak. Antes,
> encerrava só a do Django, e a entrada seguinte não pedia senha, um problema em computador
> compartilhado.
>
> Revisado em 2026-12-22 ([ADR 0009](../../docs/adr/0009-padrao-keycloak-tre-pi.md)), com a
> configuração do Keycloak de produção levantada pelo Laboratório: o cliente segue o padrão do realm
> e recebe CPF e vínculo no ID token (FR-111); o e-mail editável pela pessoa passou a risco aceito;
> trocas de e-mail são registradas; o Keycloak local imita o de produção.

**Decisão**: o backend é um cliente OIDC *confidential* do **Keycloak 24.0.4 (realm TRE-PI)**, o
único provedor de login, com **`mozilla-django-oidc`** (Authorization Code Flow com PKCE). Depois do
login, a sessão é do Django: cookie `HttpOnly`, `Secure`, `SameSite=Lax`, com proteção CSRF. O
Angular é servido na mesma origem que a API e não manipula tokens. A API Ninja usa autenticação por
sessão com CSRF.

### Configuração

| Item | Valor |
|---|---|
| Endereços | `OIDC_ISSUER` e `OIDC_OP_*` (autorização, token, JWKS) |
| Endereço de saída (novo) | `OIDC_OP_END_SESSION_ENDPOINT`, o endereço público do Keycloak, porque é o navegador que o abre |
| ID token na sessão (novo) | `OIDC_STORE_ID_TOKEN = True`, fixo no código |
| Credenciais | `OIDC_RP_CLIENT_ID`, `OIDC_RP_CLIENT_SECRET` |
| Conta aceita | domínio do `email` em `OIDC_ALLOWED_DOMAINS` |
| `username` | `preferred_username` |
| "Entrar com outra conta" | `prompt=login` |

- Escopo `openid email profile`, assinatura RS256 conferida pelo JWKS, e `iss` e `aud` conferidos.
- **A aplicação não inicia** (`ImproperlyConfigured`) se `OIDC_ALLOWED_DOMAINS` estiver vazio ou se
  faltar credencial ou endereço. Assim, um esquecimento não abre o sistema a qualquer conta.
- **Claims lidas do ID token já validado** (`get_userinfo` sobrescrito), sem chamada ao *userinfo*.
- **`email_verified`** não é exigido, porque contas vindas do Active Directory podem trazê-lo como
  falso (no realm de produção, "Verify email" está desligado).
- **E-mail editável pela pessoa** (risco aceito, ADR 0009): no realm de produção, o atributo `email`
  pode ser editado pelo próprio usuário. Como ele define os acessos de FR-006 e FR-007, alguém
  poderia trocá-lo por um e-mail livre do domínio que esteja nessas listas. Proteções: o realm
  proíbe e-mails repetidos ("Duplicate emails" desligado), o Castanha recusa e-mail de outro `sub`
  (FR-108) e registra cada troca (`EmailChange`, abaixo).
- **Sem conferir "e-mail = `username`@domínio"**: em produção o `username` costuma ser a parte local
  do e-mail, mas pode haver exceções, e a conferência recusaria pessoas legítimas.
- E-mails e domínios são comparados em minúsculas, pelo domínio inteiro (sem aceitar subdomínios).

### Identidade do usuário

- O usuário é reconhecido **somente** por `oidc_sub`. O padrão da biblioteca, que é procurar pelo
  e-mail, é substituído (`filter_users_by_claims`).
- **E-mail já cadastrado com outro `sub`** (FR-108): a entrada é recusada, sem criar nem alterar
  usuário. Vale também quando o e-mail de um usuário existente muda para o de outro, e quando a
  conta é recriada no Keycloak com o mesmo e-mail. A unicidade de `lower(email)` no banco cobre
  pedidos simultâneos.
- No primeiro acesso, o sistema cria o `User` só com `sub`, login, nome e e-mail (FR-002), e não grava
  outras *claims*. Se `name` não vier, usa a parte do e-mail antes do `@`. O campo `last_login` do
  Django é desligado (`last_login = None` no modelo), porque nenhum requisito precisa dele.
- **Troca de e-mail** (FR-102): quando um usuário ativo entra com e-mail diferente do cadastrado, o
  `sign_in` atualiza o cadastro e cria um `EmailChange` só com o usuário e a data e hora, na mesma
  transação. Os e-mails antigo e novo não são gravados (FR-103). O registro aparece só no painel de
  emergência, somente leitura, e é guardado como os demais registros de auditoria. Mudança só de
  maiúsculas não conta, porque o e-mail é comparado em minúsculas.
- Os perfis Laboratório e Gestão ficam **no banco da aplicação**, não no provedor, porque são
  concedidos dentro do sistema (FR-004, FR-005). Eles são lidos do banco a cada requisição, o
  que garante a revogação "a partir da próxima ação".
- Os membros iniciais do Laboratório (FR-006) vêm da variável `LAB_INITIAL_MEMBERS` (lista de
  **e-mails**). O perfil é aplicado **somente quando o usuário é criado** (primeiro acesso), com
  registro em `RoleGrant` e responsável "sistema". Assim, quem for removido depois não volta ao
  Laboratório ao entrar de novo.

### Entrada recusada

O *callback* redireciona à tela pública `/acesso-recusado?motivo=<código>`, que não inicia o login
sozinha. O endereço nunca leva o e-mail.

| Motivo | Quando | A tela diz | Registro (FR-107) |
|---|---|---|---|
| `dominio` | conta de fora dos domínios | só a conta institucional é aceita; a tentativa foi registrada; link para `/privacidade`; "Entrar com outra conta" | `AccessRefusal` |
| `cadastro` | e-mail já cadastrado com outro `sub` | procure a TI, que pode liberar o e-mail (R11, FR-110) | não |
| `desativado` | `is_active=false` | procure a TI | não |
| `falha` | conta sem e-mail, provedor fora do ar, erro no fluxo | tente de novo ou procure a TI | não |

- **Ordem das conferências**: sem e-mail (`falha`) → domínio (`dominio`) → `cadastro` →
  `desativado`.
- `AccessRefusal` guarda só e-mail, data e hora, e aparece somente no painel de emergência (R11). Um
  *job* diário apaga os registros com mais de `ACCESS_REFUSAL_RETENTION_DAYS` (padrão 90).
- As mensagens de log da biblioteca que citam o e-mail são substituídas (FR-104).
- Toda conta de fora que se autentica no Keycloak chega ao *callback* e é registrada. (Com o Google
  "Interno", o próprio Google barrava essas contas sem que o catálogo soubesse; esse limite deixou
  de existir.)
- **Provedor fora do ar** (FR-109): se ele cair antes do redirecionamento, o navegador mostra o próprio
  erro, porque a página é do provedor. `falha` cobre o que chega ao *callback*, inclusive erro ou tempo
  esgotado ao obter o token ou o JWKS. As sessões abertas não consultam o provedor e continuam valendo.

### Sessão e saída

- **Duração da sessão** (FR-009): no login, a sessão recebe uma data de expiração fixa
  (`SESSION_MAX_HOURS`, padrão 8), que o uso não prolonga. Se a sessão no Keycloak ainda valer, o
  novo login não pede senha; para uma conta desligada, ele falha. `is_active` é conferido em cada
  pedido e também no login, porque a TI pode desativar a pessoa pelo painel.
- **Sessão encerrada durante a escrita**: ao receber `401`, a SPA mantém o formulário em memória,
  avisa e abre o login em outra aba. O envio é repetido depois. Nada é gravado no navegador. O aviso
  diz que a conta institucional pode continuar aberta e leva a `/sair` quem usa um computador
  compartilhado.

**Sair** (FR-009, *RP-Initiated Logout*):

1. "Sair" abre `/sair`, uma tela pública da SPA, que avisa que a saída encerra também a conta
   institucional e as sessões em outros sistemas. Abrir a tela não encerra nada.
2. "Cancelar" volta à página anterior pelo histórico do navegador, o que serve também ao painel de
   emergência. Sem página anterior, vai para `/ideias` ou, sem sessão, para `/`.
3. "Confirmar" envia `POST /oidc/logout/`, com CSRF. O Django lê o ID token da sessão, encerra a
   sessão e só então redireciona ao `OIDC_OP_END_SESSION_ENDPOINT`. Assim, a sessão do catálogo
   termina mesmo com o Keycloak fora do ar.
4. Os parâmetros são `client_id`, `post_logout_redirect_uri={APP_BASE_URL}/?saiu=1` e, se houver ID
   token, `id_token_hint`.
5. O Keycloak encerra a sessão dele e volta à página inicial, que mostra "Você saiu" quando há
   `saiu=1` e ninguém está com a sessão aberta. O parâmetro só escolhe o texto.

Comportamento conferido num Keycloak 24.0.4 com o realm de desenvolvimento, sempre com `client_id` e
o endereço de volta:

| Situação | Resposta do Keycloak |
|---|---|
| `id_token_hint` da sessão aberta | encerra e volta direto; a entrada seguinte pede senha |
| O mesmo, com o ID token já vencido | igual: o vencimento não impede a saída |
| Sem `id_token_hint`, com sessão aberta no Keycloak | pede confirmação na tela dele (aceito) |
| `id_token_hint` de outra sessão ou de outra conta | pede confirmação na tela dele (aceito) |
| Sem sessão no Keycloak, com ou sem `id_token_hint` | volta direto |
| Endereço de volta diferente do cadastrado, inclusive sem o `?saiu=1` | erro 400, sem sair |

O ID token vencido importa porque ele dura minutos, e a sessão do catálogo, até 8 horas. Não é preciso
renová-lo.

Cuidados na implementação:

- **`OIDC_STORE_ID_TOKEN` não basta**: o `authenticate()` de `accounts/oidc.py` substitui o da
  biblioteca e não chama `store_tokens`. É preciso guardar o ID token explicitamente.
- **Guardar depois de `auth.login()`**: ele esvazia a sessão quando havia outro usuário nela, e o
  ID token guardado antes se perderia.
- **A view da biblioteca não serve como está**: ela só chama o provedor se `request.user` estiver
  autenticado. Uma pessoa desativada ou com a sessão expirada sairia só do catálogo. A nossa
  redireciona ao Keycloak em todos os casos.
- **Dados pessoais no ID token** (FR-111, ADR 0009): no realm de produção, ele traz nome, e-mail,
  login, **CPF e vínculo com o TRE** (mapeadores `cpf` e `vinculoTre` do escopo `profile`, com *Add
  to ID token*) e outros dados do perfil que estiverem preenchidos. O ID token é guardado inteiro,
  como chegou, porque o Keycloak confere a assinatura do `id_token_hint`: não dá para tirar as
  *claims* a mais. Fica só na sessão do servidor, nunca é entregue à SPA, ao painel de emergência
  (o modelo `Session` não é registrado no admin) nem aos logs (FR-104), e passa pelo navegador apenas
  no endereço do redirecionamento da saída. O `sign_in` copia para o `User` só `sub`, login, nome e
  e-mail; nenhuma outra *claim* é lida. Os registros de acesso do Keycloak e do seu proxy ficam com a
  TI.
- **Limpeza das sessões**: sair apaga a linha da sessão. Quem deixa a sessão expirar deixa a linha,
  com o ID token, até o *job* diário de retenção (R14), que executa o `clearsessions` do Django: no
  máximo 1 dia depois do vencimento (FR-111).
- **Sessões apagadas na hora** (FR-111): desativar a pessoa no painel (`is_active` de `true` para
  `false`), "Liberar e-mail" e "Eliminar dados pessoais" chamam `end_sessions(user)`, que percorre as
  sessões não vencidas, decodifica cada uma e apaga as de `_auth_user_id` igual ao usuário. Com
  cerca de 2 mil servidores e sessões de até 8 horas, a varredura é pequena. Antes, a pessoa só
  perdia o acesso no pedido seguinte, e a linha ficava até vencer.

**Limites**: um sistema que não recebe o aviso de saída do Keycloak pode manter a própria sessão até
ela expirar. O inverso também vale: sair por outro sistema não encerra a sessão do catálogo, que
continua até o fim do prazo.

### Página inicial e endereços

- `/` passa a ser a página inicial pública: apresentação do sistema e "Entrar", que leva a
  `/oidc/authenticate/`. Não inicia o login sozinha. Com a sessão aberta, o botão leva a `/ideias`.
- O catálogo passa de `/` para `/ideias`, com o *guard* de sessão. `LOGIN_REDIRECT_URL` passa a
  `/ideias`, assim como o "Ir para o catálogo" do painel de emergência.
- `/saida` deixa de existir, sem redirecionamento, porque ainda não há usuários reais.

### Uso em produção

Configuração do Keycloak de produção, levantada pelo Laboratório só por leitura no console de
administração (2026-12-22):

| Item | Produção |
|---|---|
| Versão | Keycloak **24.0.4**, a mesma do Compose: o comportamento da saída conferido acima vale para ela |
| Issuer | `https://keycloak.tre-pi.jus.br/realms/TRE-PI`; todos os endereços OIDC usam esse host público |
| `APP_BASE_URL` | `https://castanha.tre-pi.jus.br` |
| `OIDC_ALLOWED_DOMAINS` | `tre-pi.jus.br` |
| Usuários | vêm do AD por LDAP, modo `UNSYNCED`; `username` = atributo `cn`, em geral `nome.sobrenome`, igual à parte local do e-mail (Google Workspace); exceções possíveis |
| Clientes web dos outros sistemas | *confidential*, *Client Id and Secret*, só *Standard flow*, *Front channel logout* ligado |
| Escopos padrão de um cliente | `acr`, `email`, `profile`, `roles`, `web-origins` e escopos próprios do TRE (`clients_role_*`, `cliente_role_elcom`) |
| Escopos opcionais | `address`, `phone`, `offline_access`, `microprofile-jwt` |
| Escopo `profile` | mapeadores padrão mais `cpf` e `vinculoTre`, ambos com *Add to ID token* |
| Aba Login do realm | registro off; esqueci a senha on; lembrar-me off; e-mail como username off; login com e-mail on; e-mails duplicados off; verificar e-mail off; editar username off |
| User profile | `email` editável por `user` e `admin` |
| Sessões | *SSO Session Idle* 30 min; *SSO Session Max* 10 h |
| Tokens | RS256; *Access Token Lifespan* 10 min (o ID token tem a mesma duração) |
| Localização | ligada, padrão português do Brasil |
| Browser flow | com segundo fator DUO (não reproduzido localmente; transparente para o Castanha) |

Decisões (ADR 0009):

1. **O cliente `castanha` segue o padrão da equipe do Keycloak**, com os escopos padrão do realm,
   inclusive o `profile` com CPF e `vinculoTre`. Nada de configuração diferente. O Castanha continua
   pedindo `openid email profile`; o Keycloak acrescenta os escopos padrão do cliente de todo modo.
2. **CPF e vínculo aceitos no ID token, com registro** (FR-111): ficam no banco, dentro da sessão,
   até a saída, a desativação, a liberação do e-mail, a eliminação de dados ou, no máximo, 1 dia
   depois do vencimento. Não são copiados para o cadastro. Impacto na proteção de dados no ADR 0009.
3. **E-mail editável aceito como risco**, no lugar da antiga condição de implantação que exigia
   confirmar que ninguém altera o próprio e-mail.

Consequências para o Castanha:

- A sessão do Castanha (8 h) é menor que a *SSO Session Max* (10 h), mas maior que a *SSO Session
  Idle* (30 min). Quem fica mais de 30 min sem passar pelo Keycloak perde a sessão dele, não a do
  Castanha: a saída então volta direto, e a entrada seguinte pede senha. Nada muda no código.
- O ID token vence em 10 min; a saída com ele vencido já foi conferida (tabela acima).
- Com o DUO, a entrada pede o segundo fator. O *callback* não muda.

Cadastro do cliente pedido à TI (issue fora do repositório):

- Cliente *confidential* `castanha`, *Client Id and Secret*, só *Standard flow*, PKCE `S256`.
- *Valid redirect URIs*: `{APP_BASE_URL}/oidc/callback/`.
- *Valid post logout redirect URIs*: `{APP_BASE_URL}/?saiu=1`, exato e com o parâmetro. Sem ele, a
  saída termina num erro 400 do Keycloak.
- Escopos padrão do realm, como os demais clientes.
- O backend precisa alcançar os endereços de token e JWKS do Keycloak.
- **Troca de provedor**: exige nova decisão. Havendo usuários reais, exige antes uma migração do
  `oidc_sub` feita pela TI, fora do MVP (FR-108).

### Keycloak local imitando a produção

O realm de `infra/keycloak/tre-pi-realm.json` passa a reproduzir o que afeta o Castanha:

| Item | Hoje no realm local | Passa a |
|---|---|---|
| Escopos do cliente `castanha` | `openid`, `email`, `profile` | padrão `acr`, `email`, `profile`, `roles`, `web-origins`; opcionais `address`, `phone`, `offline_access`, `microprofile-jwt` |
| Escopo `profile` | mapeadores padrão | mais `cpf` e `vinculoTre` (atributo do usuário, *Add to ID token*, *access token* e *userinfo*) |
| User profile | `email` editável só por `admin` | `email` editável por `user` e `admin`; atributos `cpf` e `vinculoTre` declarados, visíveis e editáveis só por `admin` |
| Usuários | sem atributos | os mesmos seis, com `cpf` e `vinculoTre` fictícios |
| Esqueci a senha | off | on, com o SMTP do realm apontando para o Mailpit |
| Sessões e tokens | padrões do Keycloak, implícitos | explícitos: *SSO Session Idle* 30 min, *SSO Session Max* 10 h, *Access Token Lifespan* 10 min, RS256 |
| Front channel logout do cliente | implícito | ligado, como nos outros clientes |

- **Escopos declarados por inteiro**: quando o JSON do realm traz `clientScopes`, o Keycloak não cria
  os padrões. Por isso, a lista vem de uma exportação de um realm novo do Keycloak 24.0.4, com os
  dois mapeadores acrescentados ao `profile`.
- **CPF fictício**: 11 dígitos com dígitos verificadores inválidos, para nunca coincidir com o CPF
  de uma pessoa real. O formato real (com ou sem máscara) e os valores de `vinculoTre` não são
  conhecidos; o Castanha não os lê, então qualquer texto serve.
- **Não reproduzido**: LDAP (os usuários continuam locais), DUO, os escopos `clients_role_*` e
  `cliente_role_elcom` (papéis de outros sistemas, que não entram no ID token do Castanha).
- **Teste de conformidade**: um teste de unidade lê o JSON do realm e confere os itens da tabela, e o
  provedor OIDC falso dos testes (`keycloak` em `tests/conftest.py`) passa a emitir `cpf` e
  `vinculoTre`, para que os testes de FR-111 rodem com as mesmas *claims* da produção. O contêiner
  do backend não enxerga `infra/`. Por isso, o `x-backend` do `compose.yaml` monta `./infra/keycloak`
  só para leitura em `/infra/keycloak`. A montagem vale só para desenvolvimento e testes; a imagem
  não muda.

**Justificativa**: o JavaScript nunca recebe tokens (menos superfície para XSS roubar credenciais; o
ID token só passa pelo navegador no redirecionamento da saída),
o fluxo é o padrão do Django e não há validação de JWT a cada chamada. Um único provedor mantém
`accounts/oidc.py` pequeno, sem regras condicionais, e permite encerrar a sessão do provedor ao sair.

**Alternativas consideradas**:

- *SPA com PKCE (`keycloak-angular`) + API validando bearer JWT*: popular, mas expõe tokens ao
  JavaScript e exige renovação de token no front e validação de JWKS no back. Não traz
  vantagem para um sistema de mesma origem.
- *`django-allauth`*: aceita vários provedores ao mesmo tempo e cadastro local, mais do que o
  necessário para um único provedor (YAGNI).
- *Google Workspace, sozinho ou como opção configurável* (adotado até 2026-12-21): o Google não
  oferece a um aplicativo como encerrar a sessão da conta Google da pessoa, e a nova saída depende
  disso. Mantê-lo como opção deixaria a saída diferente conforme a instalação (ADR 0007).
- *Encerrar só a sessão do catálogo e orientar a sair da conta* (adotado até 2026-12-21): depende de
  a pessoa seguir a orientação e deixa a conta aberta em computador compartilhado.
- *Sair sem a tela de confirmação do catálogo*: a pessoa perderia as sessões em outros sistemas sem
  aviso.
- *Usar só a confirmação do Keycloak, sem `id_token_hint`*: a tela dele não explica o efeito nos
  outros sistemas nem permite cancelar e voltar.
- *Os dois provedores ativos juntos*: a mesma pessoa poderia ter dois usuários e votar duas vezes.
- *Links mágicos por e-mail*: não comprovam o nome, exigem um e-mail a cada sessão e dependem da
  entrega do e-mail para entrar.
- *Reconhecer a pessoa pelo e-mail após a troca*: um e-mail reaproveitado herdaria a conta de outra
  pessoa (recusado na clarificação).
- *Pedir à TI um cliente sem CPF e `vinculoTre`* (escopo `profile` próprio ou mapeadores desligados):
  foge do padrão da equipe do Keycloak e cria uma exceção a manter (ADR 0009).
- *Guardar só parte do ID token*: o Keycloak confere a assinatura do `id_token_hint`, e um token
  alterado não serve. Guardar só o `sid` exigiria outra forma de saída, sem o `id_token_hint`.
- *Pedir à TI que o e-mail não seja editável*: decisão de quem administra o realm; o risco foi aceito
  (ADR 0009).
- *Registrar os e-mails antigo e novo na troca*: ajudaria a investigar, mas guardaria dados pessoais
  além de FR-103; quem e quando bastam para a TI conferir no Keycloak.
- *Sessão própria com ligação ao usuário* (modelo de sessão com FK) ou *`django-user-sessions`*:
  facilitaria apagar as sessões de alguém, mas troca o mecanismo de sessão ou acrescenta uma
  dependência para uma varredura pequena.
- *LDAP local*: reproduziria a origem dos usuários, mas o Castanha só vê o ID token, igual com ou sem
  LDAP.

**Premissa registrada**: só é possível conceder perfil a quem já entrou no sistema ao menos uma
vez, pois antes disso o usuário não existe localmente. A tela de concessão informa isso.

**Fontes**: [OpenID Connect RP-Initiated Logout](https://openid.net/specs/openid-connect-rpinitiated-1_0.html),
[Keycloak 24 — Securing applications with OIDC](https://www.keycloak.org/docs/24.0.4/securing_apps/)
e [mozilla-django-oidc](https://mozilla-django-oidc.readthedocs.io/en/stable/settings.html).

---

## R3. Tarefas assíncronas e e-mail (FR-015, FR-018, FR-091, SC-004, SC-005)

**Decisão**: **Celery + Redis**, para duas tarefas assíncronas reais: avaliação por IA e envio
de e-mail. O **Celery beat** reenvia e-mails pendentes e recupera avaliações travadas.

- **Filas separadas**: a avaliação por IA usa a fila `ai`, com o contêiner `worker-ai`. Todo o resto
  usa a fila padrão, com o `worker`. Assim, chamadas à IA de até 120 s não atrasam os e-mails
  (SC-005). A imagem é a mesma.

- **E-mail com *outbox***: cada evento grava uma `Notification` (destinatário, motivo, assunto
  e corpo já renderizados) **na mesma transação** da ação. `transaction.on_commit` enfileira o
  envio. A tarefa tenta enviar com *retry* exponencial. Um *job* periódico (a cada minuto)
  reenvia as pendentes ou que falharam (até N tentativas). Se o SMTP estiver fora, nenhuma ação
  do usuário falha (FR-091).
- **Anonimato no e-mail**: o corpo é renderizado no momento do evento a partir de *templates*
  que recebem um contexto já filtrado pela política de anonimato (R7). Nenhum *template* de
  e-mail enviado a terceiros recebe o objeto autor.
- **Dev/testes**: Mailpit no Docker Compose. Nos testes automatizados, o backend de e-mail em
  memória do Django.

**Justificativa**: há assincronia real (a IA pode levar minutos; o SMTP pode cair), e o Celery
está previsto na constituição. O *outbox* garante que nenhum e-mail se perde quando o
Redis ou o SMTP falham.

**Alternativas consideradas**: *threads ou `asyncio` no processo web* (perde trabalho em
reinício, sem *retry*); *django-q / Dramatiq* (fora das Restrições Técnicas); *Celery sem
outbox* (perde a notificação se o Redis estiver fora no momento do commit).

---

## R4. Integração com a IA via LiteLLM (FR-015 a FR-020, FR-027, Princípio II, Princípio V)

**Decisão**: o framework Python **Agno** (`agno`, versão fixada no `uv.lock`; a mais recente
no PyPI em 2026-12-17 é a 3.3.4, de 14/12/2026) é a camada de acesso ao modelo. Ele se conecta
**exclusivamente** à API interna do LiteLLM do TRE pelo endpoint compatível com a OpenAI.

- **Classe de modelo**: `from agno.models.litellm import LiteLLMOpenAI`, uma subclasse de
  `OpenAILike` feita para o proxy do LiteLLM. Ela recebe `id=AI_MODEL`,
  `base_url=LITELLM_BASE_URL` e `api_key=LITELLM_API_KEY`, todos vindos de variáveis de
  ambiente e **sempre passados explicitamente**. A classe genérica
  `agno.models.openai.like.OpenAILike` fica como reserva, caso a classe específica deixe de
  servir. Por baixo, as duas usam o pacote `openai` como cliente HTTP, então ele entra como
  dependência transitiva. Fontes:
  docs.agno.com/integrations/models/gateways/litellm-openai/overview e
  docs.agno.com/models/openai-like.
  - **Confirmado na implementação (2026-12-18)**: na versão 3.3.4, `agno.models.litellm` não pode ser
    importado sem a biblioteca `litellm`, recusada nas alternativas abaixo. Por isso, usa-se a reserva
    `OpenAILike`, com o mesmo `base_url` e a mesma chave. O `openai` também não vem com o Agno: entra
    pelo extra `agno[openai]`.
- **Agente sem estado**: cada avaliação cria um `Agent` novo e o descarta ao fim. O módulo
  `ai_evaluation/client.py` é o único lugar que instancia o Agno.
- **Saída estruturada**: o agente recebe `output_schema=AIEvaluationResult`, um modelo
  Pydantic com o schema de [contracts/ai-evaluation.md](./contracts/ai-evaluation.md).
  - Se o modelo configurado suportar saída imposta pelo modelo, usa-se
    `structured_outputs=True`. Se não suportar, usa-se `use_json_mode=True`. A escolha vem da
    variável `AI_STRUCTURED_OUTPUTS`.
  - O resultado chega em `run_output.content`. A própria documentação avisa que, quando o
    *parse* falha, `content` pode vir como texto. Por isso, o código só aceita o resultado se
    `isinstance(content, AIEvaluationResult)`; caso contrário, a avaliação vira `FAILED`.
  - A validação Pydantic das notas (inteiras de 0 a 5) e das sugestões (não vazias) é feita
    sempre, mesmo que o servidor diga respeitar o schema. Qualquer desvio vira `FAILED`
    (FR-027, Edge Case "resposta inválida").
  - Fontes: docs.agno.com/input-output/structured-output/agent e
    docs.agno.com/reference/agents/agent.
- **Entrada mínima** (FR-017): o conteúdo enviado é montado por **uma única função**,
  `build_ai_payload(idea)`, que só lê `title`, `description` e os anexos. O cliente Agno
  recebe o resultado dessa função e não tem acesso a nenhum objeto `User` nem à ideia
  completa. Um teste de contrato inspeciona o que chega ao `ai-stub` e garante que não há nome,
  e-mail, `sub`, votos nem comentários (SC-007).
- **Anexos para a IA**:
  - PDF: texto extraído com `pypdf`, limitado a N caracteres.
  - Imagem: enviada como imagem pelos recursos de mídia do `Agent.run` (a API exata será
    confirmada na implementação), **somente se** `AI_SUPPORTS_VISION=true`. Caso contrário, é
    listada como não considerada.
  - Vídeo: sempre listado como não considerado.
  - A lista vai em `skipped_attachments` e aparece ao autor.
- **Controle de concorrência** (FR-019): um índice único parcial garante no máximo uma
  avaliação `pending`/`running` por ideia. Um pedido repetido retorna a avaliação em andamento.
- **Versão da ideia** (FR-020): `Idea.content_version` é incrementado a cada edição de título,
  descrição ou anexos. A avaliação guarda a versão avaliada, e a interface a mostra como
  "referente a uma versão anterior" quando as versões diferem.
- **Resiliência: o Celery é o único dono das novas tentativas**.
  - A fila, as novas tentativas com *backoff* e a recuperação de avaliações travadas ficam no
    Celery: a tarefa com `autoretry_for` e o *job* periódico que recoloca na fila avaliações
    `PENDING` antigas (IA que volta a funcionar, cenário 5 da US1) e `RUNNING` interrompidas (worker
    que caiu). Falha transitória não vira `FAILED`, salvo quando a IA
    responde a outras ideias e excede o tempo com a mesma em 3 ciclos seguidos (FR-027).
  - Uma edição antes do início cancela o pedido, para que nenhum conteúdo siga à IA sem pedido do
    autor (FR-015). As regras estão em data-model.md, "AIEvaluation".
  - Para não multiplicar tentativas (Celery × Agno × SDK), o Agno faz **uma única chamada por
    execução da tarefa**:
    - no modelo, `retries=0` (o padrão);
    - no `Agent`, `retries=0` (o padrão; esse parâmetro repete a execução inteira);
    - no cliente `openai` subjacente, `max_retries=0`, passado explicitamente. O padrão
      documentado é `None`, que deixa a decisão ao SDK, e o SDK faz novas tentativas por
      conta própria.
  - O *timeout* por chamada vem de `AI_TIMEOUT_SECONDS`.
  - Um teste unitário verifica esses três valores no agente montado.
  - Fonte: docs.agno.com/models/overview e
    docs.agno.com/models/providers/native/openai/completion/overview. A documentação não
    confirma qual é o comportamento do SDK quando o valor é `None`. Por isso o zero é explícito.

**Cuidados de LGPD e das Restrições Técnicas** (cada item tem um teste unitário sobre o agente
montado):

1. **Só o LiteLLM**: o agente **sempre** recebe `model=LiteLLMOpenAI(...)`. Sem modelo, o Agno
   cai num modelo padrão da OpenAI: `OpenAIResponses` com `gpt-5.4`, conforme
   docs.agno.com/faq/default-model. Isso violaria a restrição "nunca chamar provedores externos
   diretamente".
   - Os testes verificam a classe do modelo e que `base_url == LITELLM_BASE_URL`.
   - A variável `OPENAI_API_KEY` não é definida em nenhum contêiner da aplicação. Assim, um
     eventual uso do modelo padrão falharia em vez de chamar a OpenAI.
2. **Sem memória, sessões ou base de conhecimento**: o agente é criado sem `db`,
   `memory_manager`, `knowledge` e `learning`. Também ficam desligados
   `enable_agentic_memory`, `update_memory_on_run`, `enable_session_summaries`,
   `add_history_to_context` e `add_knowledge_to_context`. Todos já são desligados por padrão
   (docs.agno.com/reference/agents/agent), mas o código os fixa explicitamente para que uma
   mudança de padrão numa versão futura não os ligue sem aviso. Nenhum conteúdo de ideia fica
   guardado pelo Agno, e o único registro da avaliação é o `AIEvaluation` no banco.
3. **Telemetria desligada**: a variável `AGNO_TELEMETRY=false` é definida em todas as imagens
   que rodam o Agno (backend e worker). Ela desliga a telemetria de agentes, *teams* e
   *workflows* (docs.agno.com/faq/environment-variables). Além disso, o agente é criado com
   `telemetry=False` (parâmetro do `Agent`, padrão `True`). O AgentOS e as *evals* do Agno não
   são usados.
4. **Atualização do Agno**: a versão é fixada no `uv.lock`. Toda atualização revisa as notas de
   versão para verificar modelo padrão, telemetria e memória, e roda os testes dos itens 1 a 3.

**Justificativa**:

- **Expansão a outros tribunais**: isso ainda não foi discutido formalmente, mas o projeto pode
  virar uma colaboração com outros tribunais. Com o Agno como camada de acesso aos modelos,
  trocar de modelo ou de provedor (por exemplo, num tribunal com outra infraestrutura de IA)
  passa a ser uma questão de configurar outra classe de modelo, sem reescrever a integração.
  `build_ai_payload`, o schema Pydantic, os *prompts* e o tratamento de falhas continuam iguais.
- **Recursos prontos**: o Agno já oferece saída estruturada com Pydantic e suporte a mídia
  (imagens), que de outra forma seriam código próprio.
- **Custo (Princípio VI)**: o Agno é uma dependência maior que o SDK `openai`. O plano usa só o
  `Agent` com um modelo, sem *tools*, memória, *teams*, *workflows* nem AgentOS. A troca é
  aceita pela portabilidade acima.

**Provedor externo por trás do LiteLLM**: o LiteLLM do TRE repassa o conteúdo a um provedor
externo. Isso não viola a constituição, que proíbe a aplicação de chamar provedores externos
**diretamente**. Mas o conteúdo das ideias sai do TRE, o que tem três efeitos:

- os servidores são avisados no formulário e na página de privacidade (FR-100, FR-101; R14);
- o envio só acontece a pedido do autor (FR-015). O único gatilho é
  `POST /ideas/{id}/ai-evaluation`; salvar a ideia nunca envia nada por si só. No formulário, a SPA
  salva a ideia, envia os anexos e, se a caixa estiver marcada, pede a avaliação. Nessa ordem, ela
  já considera os anexos. Se um desses passos falhar, o rascunho continua salvo, e o autor pode
  usar o botão;
- `AI_ENABLED` controla todo o envio (FR-105). O padrão é `false`; o `.env.example` de
  desenvolvimento usa `true`, com o `ai-stub`. A tarefa confere o valor logo antes da chamada.
  Com a IA desligada, as avaliações ficam `PENDING`, sem gastar tentativas, e o *job* periódico as
  retoma quando ela é religada;
- em produção, a IA só é ligada depois da confirmação sobre provedor, país, retenção e
  treinamento (spec, Assumptions).

**Limite constitucional**: hoje a constituição obriga a usar **somente** a API interna do
LiteLLM do TRE. Usar provedores fora do LiteLLM, como no cenário de outro tribunal, exigiria
uma **emenda à constituição** antes de qualquer mudança de configuração. Este plano continua
restrito ao LiteLLM. A portabilidade do Agno é uma preparação, não uma autorização.

**Alternativas consideradas**:

- *SDK `openai` direto contra o LiteLLM*: era a decisão anterior. É mais enxuto e também cobre
  *timeouts* e saída estruturada, mas amarra o código ao formato da OpenAI. Trocar de provedor
  exigiria reescrever o cliente.
- *`httpx` direto*: menos dependências, mas exige código próprio de *retry*, parsing e mídia, e
  tem a mesma falta de portabilidade.
- *Biblioteca `litellm` no backend*: dispensável, porque o proxy já é o LiteLLM. Seria uma
  dependência grande, e chamar provedores a partir do backend esbarra na mesma restrição
  constitucional.

---

## R5. Anexos: validação, limpeza e entrega (FR-012 a FR-014, FR-028, FR-029, Princípio V)

**Decisão**:

- **Detecção do tipo pelo conteúdo**: `python-magic` (libmagic) sobre os primeiros bytes do
  arquivo, com uma lista de tipos permitidos: `application/pdf`, `image/jpeg`, `image/png`,
  `image/webp`, `video/mp4`, `video/webm`, `video/quicktime`. A extensão e o `Content-Type`
  enviados são ignorados. SVG (XML com script), HTML e qualquer outro tipo são recusados.
  Também se exige que o arquivo abra no parser do seu tipo (Pillow para imagem, pikepdf para
  PDF).
- **Limites** (FR-013): 5 anexos por ideia, 20 MB por PDF ou imagem e 200 MB por vídeo,
  configuráveis por variáveis de ambiente e expostos à interface por `GET /api/v1/config`.
  O limite também é aplicado no proxy e no Django (`DATA_UPLOAD_MAX_MEMORY_SIZE` e
  `FILE_UPLOAD_MAX_MEMORY_SIZE`, com arquivos grandes gravados em disco temporário).
- **Remoção de metadados** (FR-028), feita **no recebimento, antes de gravar**. Só a versão
  limpa é armazenada, então nunca existe uma cópia com metadados.
  - Imagens: Pillow aplica a orientação EXIF e regrava a imagem sem EXIF, XMP, ICC de texto nem
    GPS.
  - PDF: `pikepdf` remove o `/Info` (Author, Creator, Producer...), os metadados XMP e os
    anexos embutidos e JavaScript (`/Names/EmbeddedFiles` e `/JavaScript`, `/OpenAction`). Remove
    também os `/Metadata` de páginas e objetos, o autor das anotações (`/T`), os blocos EXIF, XMP
    e IPTC das imagens JPEG internas (sem recomprimir) e as assinaturas digitais (valor `/V` dos
    campos `/Sig`, `/Perms` e `/DSS`). A aparência visível das páginas é mantida.
  - Vídeo: não é limpo. A interface avisa o autor no envio.
  - Se a limpeza não for possível, o envio é recusado (R13).
- **Nomes** (FR-029): a chave no object storage é aleatória (`attachments/<uuid4>`), sem o nome
  original. O nome de exibição a terceiros é `anexo-<8 hex aleatórios>.<ext do tipo
  verificado>`. O nome original fica só no banco e é serializado apenas para o autor e o
  Laboratório.
- **Armazenamento**: `django-storages` (backend S3 com `boto3`) contra o `pgsty/silo`. O
  bucket é privado.
- **Entrega** (FR-014): pelo endpoint do backend
  `GET /api/v1/attachments/{id}/download`, que verifica permissão (ideia visível ao usuário) e
  transmite o objeto do S3 em *streaming*, repassando `Range` (necessário para tocar vídeo).
  Os cabeçalhos são sempre `Content-Disposition: attachment; filename="<nome conforme quem
  pede>"`, `Content-Type` = tipo verificado, `X-Content-Type-Options: nosniff`,
  `Content-Security-Policy: default-src 'none'; sandbox` e `Cache-Control: private, no-store`. Tags
  `<img>` e `<video>` exibem o conteúdo normalmente, mas abrir o link nunca renderiza o
  arquivo como página.

**Justificativa**: o *proxy* pelo backend é o único jeito de aplicar a regra de nome por
usuário (FR-029), a permissão (rascunho e ideia ocultada) e os cabeçalhos de segurança. Uma URL
pré-assinada não permite `nosniff` nem CSP por requisição. O volume esperado (uso interno,
poucos vídeos) cabe no processo web. Se pesar, um passo futuro pode delegar ao proxy com
`X-Accel-Redirect` sem mudar o contrato.

**Alternativas consideradas**: *biblioteca `filetype`* (pura Python, mas detecta pior conteúdo
textual como HTML); *URLs pré-assinadas* (ver acima); *ExifTool* (binário externo; Pillow e
pikepdf bastam para PDF e imagem); *limpar só no download* (manteria uma cópia com metadados
no storage).

---

## R6. Ciclo de vida, reversão e auditoria (FR-070 a FR-079, FR-086 a FR-088)

**Decisão**: uma máquina de estados em Python puro, num serviço de domínio
(`ideas/services/lifecycle.py`). Ela tem uma tabela de transições por papel
(`AUTHOR: {DRAFT→IN_REVIEW}`, `LAB: {...FR-071}`, `MANAGEMENT: {IN_REVIEW|REVIEW_CLOSED|
SENT_TO_MANAGEMENT → PRIORITIZED}`). Toda mudança passa por `transition(idea, to, actor,
role)`, que, numa única transação com `select_for_update` na ideia:

1. recusa se a ideia estiver ocultada (`409 idea_hidden`, FR-071) e valida a transição e o papel;
2. ao sair de "Em avaliação", marca `author_revealed=True` (e `revealed_at`), que nunca volta a
   `False` (FR-061);
3. grava um `StatusChange` (de, para, ator, papel, `actor_is_author`, data);
4. gera as `Notification` (autor; Laboratório quando o papel é Gestão, FR-073).

**Reversão** (FR-088): o serviço `revert(idea, actor, justification)` procura a mudança mais
recente **efetiva**, ou seja, que não é uma reversão e não foi revertida. Se ela for a
publicação (Rascunho → Em avaliação), a ação é recusada. Caso contrário, grava um novo
`StatusChange` com `is_revert=True`, `reverts=<mudança>`, a justificativa obrigatória e o
destino = `from_status` da mudança revertida. Repetir a ação volta um status de cada vez.
Voltar a "Em avaliação" reabre a votação, mas `author_revealed` continua `True`.

**Justificativa**: o ciclo é pequeno e fixo. Uma tabela explícita é legível, fácil de testar
exaustivamente (todas as combinações de status × papel) e não precisa de biblioteca.

**Alternativas consideradas**: *`django-fsm`/`viewflow`* (dependência para cerca de dez
transições; a biblioteca está em manutenção reduzida); *reversão por "status anterior" gravado
na ideia* (não suporta desfazer várias vezes).

---

## R7. Política de anonimato aplicada em um só lugar (Princípio III, FR-060, FR-061, FR-085, SC-006)

**Decisão**:

- Uma função de política, `can_see_author(user, idea) -> bool`:
  `idea.author_id == user.id or user.is_lab or idea.author_revealed`. O painel de emergência
  (R11) é a única leitura que não passa por ela, como exceção prevista no Princípio III. O
  acesso ao painel **não** muda o que a pessoa vê na API nem nas telas comuns.
- **Nenhum schema de saída expõe `author` diretamente.** Os schemas Ninja de ideia têm o campo
  `author: AuthorOut | None`, resolvido por um *resolver* que chama a política com o usuário da
  requisição. A mesma regra vale para o `original_name` do anexo
  (`can_see_original_filename = autor ou Laboratório`), para a avaliação da IA
  (`autor ou Laboratório`; a Gestão recebe só as notas, no painel) e para o contexto dos *templates* de e-mail.
- Não há no payload nenhum dado que permita **inferir** o autor: o JSON não leva `author_id`,
  `editable` e `vote_block_reason="AUTHOR"` só vão ao próprio autor, a lista de avaliadores não marca o autor (ele não vota),
  comentários do autor não têm marcação (FR-042) e o índice de busca não contém o autor (R1).
- **Suíte de testes de anonimato** (`backend/tests/anonymity/`): para cada endpoint que devolve
  dados de ideia (catálogo, busca, detalhe, comentários, avaliadores, painel, download de
  anexo) e para cada e-mail, ela cria uma ideia "Em avaliação" de um autor com nome e e-mail
  únicos e verifica, como servidor comum e como Gestão sem Laboratório, que nem o nome, nem o
  e-mail, nem o `sub`, nem o id do autor aparecem em lugar algum da resposta serializada
  (busca na string). Isso cobre SC-006 e serve de portão de revisão.
  - Nesse cenário, o autor não comenta. Um segundo cenário, com comentário do autor, verifica
    que o nome e o id dele aparecem **somente** em `CommentOut.author` (ou no e-mail de
    `NEW_REPLY`, como quem respondeu), sem nenhum indicador de autoria (FR-041, FR-042).
  - O que o autor escreve no título, na descrição ou nos anexos e os metadados de vídeo não
    contam como vazamento (SC-006). Os dados de teste não põem o nome do autor nesses campos.
  - A suíte também verifica que Servidor, Laboratório e Gestão recebem 403 em `/admin/`.

**Justificativa**: centralizar a regra torna a revisão exigida pela constituição verificável:
basta conferir a política, os *resolvers* e a suíte.

---

## R8. Média, contagem e ordenação por avaliação (FR-034, FR-052, FR-081, SC-002)

**Decisão**: campos desnormalizados em `Idea`: `vote_count` e `vote_sum`. Eles são atualizados
no mesmo serviço e transação do voto (`select_for_update` na ideia; o voto é *upsert* por
`unique(user, idea)`). A média é `vote_sum / vote_count`, arredondada a uma casa na
serialização. A ordenação por avaliação usa `ORDER BY (vote_sum::numeric / NULLIF(vote_count,0))
DESC NULLS LAST, vote_count DESC, published_at DESC`, com índice de expressão.

**Justificativa**: a ordenação por média é a mais usada (catálogo e painel). Com a média na
linha, a consulta não precisa de `GROUP BY` sobre votos. A atualização transacional evita
divergência. `select_for_update` serializa votos concorrentes na mesma ideia, o que é
aceitável no volume esperado.

**Alternativas consideradas**: *agregar com `annotate(Avg, Count)` a cada listagem* (correto e
simples, mas junta todos os votos em cada página; viável em 5.000 ideias, porém sem índice para
ordenar); *view materializada* (atualização assíncrona, resultado defasado, contraria SC-002).

**Verificação**: um teste de integração recalcula `vote_sum`/`vote_count` a partir de `Vote` e
compara com os campos desnormalizados depois de sequências de votos e trocas.

---

## R9. Frontend (Princípio IV, FR-092, FR-093, SC-010)

**Decisão**:

- **Angular 21** (a versão com tag LTS em dez/2026: o 22 está em suporte ativo, sem LTS ainda;
  confirmar no início da implementação), com componentes *standalone*, *signals*, *router* com
  *guards* por perfil (a fonte da verdade é sempre o backend) e `HttpClient` com
  `withXsrfConfiguration` lendo o cookie CSRF do Django.
- **Tailwind CSS** para o estilo. Nenhuma biblioteca de componentes: os poucos componentes
  interativos (estrelas, diálogo de confirmação, *upload*) são próprios, seguindo os padrões
  ARIA do WAI-ARIA APG.
- **Votação por estrelas acessível**: grupo de `radio` nativos (`role="radiogroup"`, rótulos
  "1 estrela" a "5 estrelas"). Um clique ou seleção pelo teclado envia o voto imediatamente,
  sem confirmação (FR-030). O resultado é anunciado por `aria-live="polite"`.
- **Testes**: Vitest (o *runner* padrão do Angular CLI) para unidades e componentes; Playwright
  para as jornadas ponta a ponta; `@axe-core/playwright` em cada tela para as verificações
  automáticas de acessibilidade (base para eMAG/SC-010), complementadas por um roteiro manual
  de teclado e leitor de tela em [quickstart.md](./quickstart.md).
- **Entrega**: build estático servido por um contêiner `nginx`, que também faz proxy de `/api`,
  `/oidc` e `/admin` para o Django. Assim, front e back ficam na mesma origem (cookies de sessão
  e CSRF sem CORS).

**Alternativas consideradas**: *Angular Material/PrimeNG* (camada visual a mais, conflita com
Tailwind; a acessibilidade de bibliotecas genéricas ainda precisa ser validada para o eMAG);
*servir o build pelo Django/WhiteNoise* (mistura responsabilidades e acopla o deploy do front
ao do back).

---

## R10. Testes, ambiente e estrutura (Princípio I, Restrições Técnicas)

**Decisão**:

- **Backend**: `pytest` + `pytest-django` + `factory_boy`. As camadas de teste são: `unit`
  (política de anonimato, máquina de estados, montagem do payload da IA, detecção de tipo),
  `integration` (serviços com banco real PostgreSQL 18, busca FTS, outbox), `contract` (schemas
  da API contra [contracts/api.md](./contracts/api.md), usando o OpenAPI gerado pelo Ninja) e
  `anonymity` (R7). A IA é substituída por um servidor falso (stub HTTP) nos testes. O S3 usa o
  próprio Silo do Compose.
- **Gerência de dependências Python**: `uv` com `pyproject.toml` e `uv.lock`.
- **Docker Compose** com todos os serviços: `backend`, `worker` e `worker-ai` (Celery), `beat`, `frontend`
  (nginx), `db` (postgres:18), `redis`, `silo` + `mc` (cria o bucket), `keycloak` (24.0.4, com
  realm TRE-PI de desenvolvimento importado), `mailpit` e `ai-stub` (só em dev/testes). Os
  testes rodam com `docker compose run --rm backend pytest`.
- **Login nos testes**: os E2E usam o Keycloak do Compose. As regras de login (domínio, `sub`,
  recusas) são testadas em `integration`, com ID tokens assinados por uma chave de teste e respostas
  HTTP simuladas, sem depender do Keycloak ([quickstart.md](./quickstart.md), §11).
- **Configuração**: tudo por variáveis de ambiente (`django-environ`), sem nada exclusivo do
  Compose, como exige a constituição para o OpenShift futuro.
- **Registros de arquitetura**: ADRs curtos em `docs/adr/`. Os primeiros são a busca em
  PostgreSQL FTS (R1), a sessão OIDC no backend (R2), a entrega de anexos via backend (R5), a
  política de anonimato centralizada (R7), o Agno como camada de acesso ao LiteLLM (R4) e o
  painel de emergência (R11).

---

## R11. Painel de emergência da TI (FR-007, Princípio III)

**Decisão**: usar o **Django admin** em `/admin/`, com um `AdminSite` próprio. Ele serve só para
modificações não previstas nas demais telas.

- **Quem entra**: a variável `EMERGENCY_ADMIN_USERS` lista os **e-mails** autorizados
  (vazia por padrão, ou seja, ninguém entra). A autorização é calculada a cada requisição a
  partir da configuração e de `is_active`. `is_staff`, `has_perm` e `has_module_perms` do `User`
  usam esse cálculo. Não há campo no banco que dê acesso; assim, ninguém concede acesso pelo
  próprio painel. `is_lab` e `is_management` não contam.
- **Login**: só pelo OIDC. A tela de login com senha do admin é substituída por um
  redirecionamento ao provedor de login (R2), e a troca de senha é desativada. Quem está autenticado sem
  autorização recebe 403.
- **Saída**: o "Sair" do admin (`/admin/logout/`, só `POST`) redireciona a `{APP_BASE_URL}/sair`, sem encerrar a sessão. O endereço é absoluto, assim como o de "Ir para o catálogo" (`{APP_BASE_URL}/ideias`), porque o painel pode ser aberto direto no backend, que não serve a SPA. A partir
  daí, o fluxo é o do resto do sistema (R2, FR-009), e "Cancelar" volta ao painel. A tela de saída própria do admin não é usada.
- **O que mostra**: todos os modelos, inclusive autor e notas individuais (exceção de FR-007).
  O conteúdo dos anexos não é servido pelo painel. A SPA não tem link para ele.
- **Registro das alterações**: o `LogEntry` do Django já grava quem, qual objeto, quais campos e
  quando, para inclusão, alteração e exclusão (também nas exclusões em lote, desde o Django
  5.1). Ele aparece no painel somente para leitura. A exclusão de `User` é desativada, porque
  apagaria em cascata os registros daquela pessoa. `oidc_sub`, `username`, `email` e
  `full_name` são somente leitura, pois definem a identidade e o acesso: se o e-mail fosse editável,
  quem está no painel poderia dar acesso a outra pessoa. As únicas mudanças possíveis neles são as ações
  "Eliminar dados pessoais" (R14) e "Liberar e-mail". O `__str__` dos modelos traz só o tipo e o
  id, porque o `LogEntry` o copia para um registro permanente; nomes e títulos aparecem no painel por
  `list_display`. Em `StatusChange` e `ModerationAction`, só `justification` é editável, para retirar
  dados pessoais (FR-102). `RoleGrant` é somente leitura, porque define também o voto de ex-membros (R12).
- **Exclusão de conteúdo** (FR-089): ideias publicadas e comentários não podem ser excluídos no painel. O
  admin barra a exclusão de um objeto quando não pode excluir os registros ligados a ele, e os de
  auditoria são permanentes (FR-103). A TI elimina os dados editando os textos, inclusive
  `AIEvaluation.suggestions`, e excluindo os anexos. Rascunhos, votos e anexos podem ser excluídos.
- **Recusas de acesso** (FR-107): `AccessRefusal` aparece só aqui, sem inclusão nem alteração. A
  exclusão é permitida, para atender a pedidos do titular (FR-102).
- **Contas de setor** (FR-001): ao identificar uma, a TI desmarca `is_active`.
- **"Liberar e-mail"** (FR-110): ação sobre um `User`, para a recusa `cadastro` (R2). Numa transação, troca
  `email` e `username` por valores neutros e únicos, gerados a partir do id (e-mail no domínio reservado
  `.invalid`), põe `is_active=false`, apaga as `Notification` não enviadas a ele e grava um `LogEntry` sem os
  valores antigos. `oidc_sub`, `full_name`, perfis e conteúdo, inclusive rascunhos, ficam. A pessoa entra depois como `User` novo.
  - A página de confirmação pede que a TI confira a identidade e avisa se o e-mail está em
    `LAB_INITIAL_MEMBERS` ou `EMERGENCY_ADMIN_USERS`. Se ele passou a outra pessoa, é preciso retirá-lo
    antes; senão, ela herdaria esses acessos ao entrar. Avisa também se o cadastro é o último membro ativo
    do Laboratório (FR-005).
  - *Alternativa recusada*: vincular o novo `sub` ao cadastro existente. Manteria ideias e votos, mas um
    erro entregaria a conta a outra pessoa, e não resolveria o e-mail reaproveitado.
- **Efeitos que não podem ser esquecidos**: o painel não passa pelos serviços de domínio. Só as
  `CHECK` e as `UNIQUE` do banco valem, e nenhum e-mail é enviado. Uma faixa fixa no painel
  avisa isso. Duas exceções chamam o serviço, porque um erro ali seria silencioso:
  - incluir, alterar ou excluir um `Vote` recalcula `vote_sum` e `vote_count` da ideia (R8);
  - mudar `is_lab` ou `is_management` usa o serviço de perfis, que grava o `RoleGrant` e protege
    o último membro ativo do Laboratório. A regra de voto de ex-membros depende desse registro (R12).

**Justificativa**: o admin já vem no Django, com registro de alterações, e não acrescenta
dependência nem tela própria (Princípio VI). Guardar a autorização na configuração atende a
FR-007 e faz a revogação valer assim que a configuração é aplicada.

**Alternativas consideradas**: *`is_staff`/`is_superuser` no banco* (quem está no painel poderia
autorizar outras pessoas); *papel no Keycloak* (depende da administração do realm, e FR-007 pede
configuração do sistema); *`django-auditlog` ou `django-simple-history`* (guardam também os
valores anteriores, mas são dependências novas, e FR-007 só pede quem, o quê e quando);
*acesso direto por SQL* (sem registro das alterações).

---

## R12. Quem não pode votar: Laboratório, ex-membros e TI do painel (FR-036, FR-037)

**Decisão**: a data de saída vem do `RoleGrant` (`role=LAB`, `action=REVOKE`) mais recente do
usuário, sem campo novo. A política `vote_block_reason(user, idea)` devolve o primeiro motivo
aplicável, ou nulo se o voto é permitido:

1. `VOTING_CLOSED`: a ideia não está em `IN_REVIEW`.
2. `AUTHOR`: o usuário é o autor.
3. `LAB`: o usuário é do Laboratório.
4. `EMERGENCY_ADMIN`: o usuário tem acesso ao painel de emergência (mesmo cálculo de R11).
5. `FORMER_LAB`: há saída registrada e `idea.published_at <= data da saída`.

O serviço de voto e o campo `can_vote` usam a mesma função. A API devolve o motivo em
`vote_block_reason`, para a tela explicá-lo. Reabrir a votação não muda `published_at`, então o
bloqueio continua (FR-036).

O bloqueio da TI dura enquanto a pessoa estiver em `EMERGENCY_ADMIN_USERS` (FR-037). Como o
acesso vem da configuração, o sistema não registra a data em que ele termina. Por isso, não há
para a TI uma trava posterior como a dos ex-membros do Laboratório.

**Justificativa**: uma única fonte para a data, já auditada. A consulta é feita só na página da
ideia e no voto, não nas listagens.

**Alternativas consideradas**: *campo `lab_left_at` no `User`* (duplica o `RoleGrant` e pode
divergir); *guardar quais ideias cada membro viu* (mais dados pessoais e mais complexidade; a
spec adotou a regra pela data).

---

## R13. Recusa quando os metadados não podem ser removidos (FR-028)

**Decisão**: o envio é síncrono e segue a ordem tipo → limites → limpeza → conferência →
gravação. A conferência reabre o arquivo limpo e verifica que os metadados tratados em R5 não
estão mais lá. Qualquer falha de abertura, limpeza ou conferência devolve
`422 metadata_not_removable`, com mensagem que diz o motivo e como corrigir (por exemplo, "O PDF
tem senha. Salve uma cópia sem senha e envie de novo."). Nada é gravado no storage nem no banco,
e o arquivo temporário é descartado.

- PDF que exige senha para abrir: recusado. PDF que abre sem senha, só com restrições de uso, é
  limpo e aceito.
- Arquivo corrompido: recusado. Se o `pikepdf` conseguir repará-lo ao abrir, o arquivo segue o
  fluxo normal.
- Formato não permitido continua sendo `415 unsupported_type`.
- PDF assinado digitalmente: aceito sem a assinatura, porque ela traz o nome de quem assinou e
  deixaria de ser válida ao regravar o arquivo. A resposta do envio traz o aviso
  `SIGNATURE_REMOVED`, e a tela o mostra ao autor.

**Justificativa**: garante que nenhum PDF ou imagem entre sem limpeza, e o autor resolve na hora.

**Alternativas consideradas**: *limpar em segundo plano* (o autor só saberia do erro depois);
*aceitar e restringir a visibilidade* (recusado na clarificação).

---

## R14. Avisos de privacidade, retenção e registros técnicos (FR-010, FR-017, FR-021, FR-063, FR-094, FR-100 a FR-104, FR-107)

**Decisão**:

- **Aviso fixo** (FR-010): componente `privacy-notice`, sempre visível no formulário da ideia e
  na área de anexos, sem botão nem confirmação, ligado aos campos por `aria-describedby`. Ao
  escolher um vídeo, aparece também o aviso de que os metadados são mantidos (FR-028). Não há
  detecção automática de nomes.
- **Entrada da IA** (FR-017, SC-007): título, descrição e conteúdo dos anexos vão como estão. O
  teste de contrato verifica o que o **sistema** acrescenta e usa dados sem nomes no texto.
- **Retenção** (FR-094): um *job* diário do Celery beat apaga as `Notification` com
  `sent_at` ou, quando nunca foram entregues, com `created_at` mais antigo que
  `EMAIL_RETENTION_DAYS` (padrão 90). O mesmo *job* apaga os `AccessRefusal` com mais de
  `ACCESS_REFUSAL_RETENTION_DAYS` (padrão 90) (FR-107) e as sessões expiradas do Django, que guardam o
  ID token (R2).
- **Página de privacidade** (FR-100): rota estática `/privacidade` na SPA, acessível sem login. Os
  prazos, o canal do encarregado e o texto sobre o provedor de IA vêm de `GET /config`
  (`EMAIL_RETENTION_DAYS`, `ACCESS_REFUSAL_RETENTION_DAYS`, `PRIVACY_CONTACT`, `AI_PROVIDER_NOTICE`). `AI_PROVIDER_NOTICE` é
  obrigatória quando `AI_ENABLED=true`. `PRIVACY_CONTACT` é obrigatória fora do ambiente de desenvolvimento.
  O texto sobre o serviço de login é fixo: o login único do TRE-PI (Keycloak), sem terceiros na entrada.
  A página informa que tentativas de entrar com conta de fora do TRE-PI são registradas com o e-mail.
  Informa também que o login envia o CPF, o vínculo com o TRE e outros dados do perfil, guardados só
  enquanto a sessão estiver aberta (FR-111), e que as trocas de e-mail são registradas só com a
  pessoa e a data e hora (FR-102).
- **Avisos no contexto** (FR-063, FR-101): textos fixos ligados aos campos por
  `aria-describedby`: nas estrelas, no formulário da ideia e, para o Laboratório em ideia não
  revelada, nos campos de comentário e de justificativa.
- **Arquivos excluídos** (FR-021): ao excluir um `Attachment` (também em cascata ou pelo painel),
  o objeto é apagado do storage depois do commit. Um *job* diário apaga objetos sem `Attachment`
  com mais de 1 hora, o que cobre falhas na remoção.
- **Direitos do titular** (FR-102): sem tela nem endpoint. A TI usa o painel de emergência. Como a
  exclusão de `User` é desativada (R11), a eliminação é feita pela ação "Eliminar dados
  pessoais", que, numa transação, troca nome, login e e-mail por valores neutros e únicos, gerados a partir do id
  (e-mail no domínio reservado `.invalid`), põe `is_active=false`, apaga todas as `Notification` destinadas à
  pessoa e os seus rascunhos, com anexos e arquivos, retira os perfis pelo serviço de perfis (com
  `RoleGrant` e sem a proteção do último membro ativo) e grava um `LogEntry` sem os valores antigos. O conteúdo é editado ou excluído à parte, inclusive
  as justificativas e as sugestões da IA (R11). Nome, login e e-mail são atualizados a cada login; a desativação impede que voltem.
  Por isso `oidc_sub` é mantido: sem ele, um novo acesso criaria outro usuário. A página de confirmação
  lembra que a pessoa precisa ter sido informada da perda do acesso e que o e-mail deve sair de
  `LAB_INITIAL_MEMBERS` e `EMERGENCY_ADMIN_USERS`, e avisa se ela é o último membro ativo do Laboratório
  (FR-005).
- **Valores neutros**: nome `Usuário removido <8 primeiros hex do id>`, login `removido-<id>` e e-mail
  `removido-<id>@removido.invalid`. "Liberar e-mail" (R11) usa os mesmos formatos de login e e-mail.
- **Usuários desativados** (FR-090): o serviço de notificações não cria e-mails para quem tem
  `is_active=false`, o que também evita envios aos endereços neutros.
- **Incidentes** (FR-106): o procedimento fica em `docs/incidentes.md`, com os passos de conter,
  registrar e comunicar.
- **Registros técnicos** (FR-104): os logs usam só ids internos. Um filtro no *logging* do Django e
  do Celery retira corpo de requisição, parâmetros de SQL e argumentos com texto. O nginx registra
  o caminho sem a *query string*, porque a busca pode conter nomes. Testes verificam que nome,
  e-mail e conteúdo não aparecem nos logs, inclusive em caso de erro.

**Justificativa**: o beat já existe (R3), então a limpeza não exige serviço novo.

**Alternativas consideradas**: *apagar o texto logo após o envio* e *guardar sem prazo*
(recusadas na clarificação); *`pg_cron`* (extensão a mais no banco).

---

## Resumo das dependências novas (Princípio VI)

| Dependência | Uso | Por que não algo mais simples |
|-------------|-----|-------------------------------|
| `mozilla-django-oidc` | Login OIDC com o Keycloak do TRE-PI (R2) | Implementar OIDC à mão é arriscado; é a biblioteca mais enxuta para Django |
| `celery[redis]` | IA e e-mail assíncronos | Previsto na constituição; há assincronia real |
| `django-storages[s3]` / `boto3` | Anexos no Silo (S3) | Padrão do ecossistema Django para S3 |
| `python-magic` | Tipo pelo conteúdo | Exigência do Princípio V; libmagic é a referência |
| `Pillow` | Validar e limpar imagens | Já é a biblioteca de imagem padrão do Python |
| `pikepdf` | Validar e limpar PDF | Remove metadados, JS e anexos embutidos com segurança |
| `pypdf` | Extrair texto de PDF para a IA | Leve, pura Python |
| `agno` | Acesso ao modelo via LiteLLM (traz `openai` como dependência transitiva) | Portabilidade de modelo e provedor sem reescrever a integração (possível colaboração com outros tribunais); saída estruturada com Pydantic e mídia prontas. Uso restrito a `Agent` + `LiteLLMOpenAI`, sem memória, armazenamento, conhecimento nem telemetria (R4) |
| `django-environ` | Configuração por ambiente | Pequena; evita código de *parsing* próprio |
| nginx (contêiner) | Servir o Angular e fazer proxy na mesma origem | Necessário para servir o SPA; evita CORS |
| Mailpit, ai-stub (só dev/teste) | Capturar e-mails; IA falsa | Testes determinísticos sem serviços reais |

Nenhum serviço de busca foi acrescentado: a busca usa o PostgreSQL já exigido (R1).
