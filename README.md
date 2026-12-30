# Castanha

Sistema interno do Cajuína LAB, o Laboratório de Inovação do TRE-PI. Toda ideia nasce de uma
semente: nele, servidores do TRE-PI cadastram suas ideias de inovação, recebem, se pedirem, uma
orientação da IA, e a comunidade vota e comenta. Durante a votação, ninguém além do Laboratório vê
o autor. O Laboratório faz a curadoria e a moderação, e a Gestão acompanha um painel e prioriza
ideias.

- Especificação, plano e decisões do sistema: [specs/001-catalogo-ideias-mvp/](specs/001-catalogo-ideias-mvp/)
- Especificação, plano e decisões da interface: [specs/002-redesign-interface/](specs/002-redesign-interface/)
- Especificação, plano e decisões do admin e do prompt da IA:
  [specs/003-admin-prompt-ia/](specs/003-admin-prompt-ia/)
- Registros de arquitetura: [docs/adr/](docs/adr/)
- Procedimento de incidentes e uso do admin: [docs/incidentes.md](docs/incidentes.md)
- Resultado da validação do MVP: [docs/validacao-mvp.md](docs/validacao-mvp.md)
- Resultado da validação da interface: [docs/validacao-redesign.md](docs/validacao-redesign.md)

## Visão geral

| Parte | Tecnologia | Onde |
|-------|------------|------|
| API REST (`/api/v1`) | Django 5.2 + Django Ninja, Python 3.14 | `backend/` |
| Interface | Angular 21 + Tailwind, com componentes próprios, servida por nginx na mesma origem ([ADR 0010](docs/adr/0010-interface-propria-com-tailwind.md)) | `frontend/` |
| Banco e busca | PostgreSQL 18, com full-text search nativo ([ADR 0001](docs/adr/0001-busca-postgresql-fts.md)) | serviço `db` |
| Tarefas assíncronas | Celery + Redis: IA (fila `ai`), e-mails e limpezas (fila `celery`) | `worker`, `worker-ai`, `beat` |
| Anexos | object storage S3 (Silo), entregues só pelo backend ([ADR 0003](docs/adr/0003-entrega-de-anexos-pelo-backend.md)) | `silo`, `mc` |
| Login | OIDC, só com o Keycloak do TRE-PI ([ADR 0002](docs/adr/0002-sessao-oidc-backend.md), [ADR 0007](docs/adr/0007-login-somente-keycloak.md), [ADR 0008](docs/adr/0008-saida-encerra-sessao-keycloak.md), [ADR 0009](docs/adr/0009-padrao-keycloak-tre-pi.md)) | `keycloak` no desenvolvimento |
| IA | Agno, ligado só ao LiteLLM do TRE ([ADR 0005](docs/adr/0005-agno-litellm.md)) | `ai-stub` no desenvolvimento |
| Admin do Laboratório | Django admin em `/admin/`, com o prompt da IA editável ([ADR 0011](docs/adr/0011-admin-do-laboratorio.md)) | `backend/config/admin_site.py` |

O anonimato do autor é decidido por uma única política, verificada por uma suíte própria
([ADR 0004](docs/adr/0004-politica-de-anonimato.md)).

As cores, a letra e as medidas da interface são variáveis do tema, em
[frontend/src/styles.css](frontend/src/styles.css); nenhum componente escreve uma cor diretamente. A
letra (Nunito, com licença SIL OFL em [frontend/public/fonts/OFL.txt](frontend/public/fonts/OFL.txt)) e
a imagem da castanha são servidas pela própria aplicação: nenhuma tela faz pedidos a outros endereços.

```text
backend/apps/   accounts, ideas, attachments, ai_evaluation, community, curation, dashboard,
                notifications (um app Django por domínio)
backend/tests/  unit, integration, contract, anonymity, performance
frontend/src/   app/core, app/shared, app/features/<tela>
frontend/e2e/   jornadas Playwright, acessibilidade (axe), larguras de tela e uso só com o teclado
infra/          realm do Keycloak, configuração do nginx e servidor falso da IA
```

## Como subir

Pré-requisitos: Docker e Docker Compose v2, com as portas 8080, 8180, 8025 e 9001 livres.

```bash
cp .env.example .env
docker compose up -d --build
docker compose run --rm backend python manage.py migrate
```

| Endereço | O que é |
|----------|---------|
| http://localhost:8080 | aplicação |
| http://localhost:8080/admin/ | admin (só para quem tem o perfil Laboratório) |
| http://localhost:8180 | Keycloak de desenvolvimento (console: `admin` / `admin`) |
| http://localhost:8025 | Mailpit, com os e-mails enviados |
| http://localhost:9001 | console do Silo |

Usuários do realm de desenvolvimento (a senha é o próprio nome do usuário; e-mail
`<usuário>@tre-pi.example`):

| Usuário | Papel no ambiente de desenvolvimento |
|---------|--------------------------------------|
| `lab1` | primeiro membro do Laboratório (`LAB_INITIAL_MEMBERS`); usa também o admin |
| `gestor1` | recebe o perfil Gestão pela tela de perfis |
| `servidor1`, `servidor2` | servidores comuns |
| `ti1` | pessoa da TI: servidor comum, sem acesso ao admin |
| `externo1` | e-mail de outro domínio, para ver a recusa de acesso |

Para popular o Castanha com ideias de teste:
`docker compose run --rm backend python manage.py seed_ideas --count 5000`.

## Como testar

Todos os testes rodam pelo Docker Compose, com o ambiente acima no ar.

```bash
docker compose run --rm backend pytest                    # backend inteiro
docker compose run --rm backend pytest tests/anonymity    # anonimato do autor (SC-006)
docker compose run --rm backend pytest tests/contract     # API contra o contrato
docker compose --profile test run --rm frontend-test      # Vitest
docker compose --profile test run --rm e2e                # jornadas E2E e axe
```

Só a verificação de acessibilidade: troque o último comando por
`docker compose --profile test run --rm e2e sh -c "npm ci && npx playwright test --config e2e/playwright.config.ts --grep @a11y"`.

Em cada tela, o E2E confere o axe em 1280 e em 320 px, a ausência de rolagem lateral em 320, 640, 768 e
1280 px e a área de toque de 44 por 44 px no celular (`e2e/a11y.ts`). Confere também o contraste das
cores do tema, o topo igual em todas as telas e a ausência de pedidos externos (`e2e/layout.spec.ts`), e
as jornadas só com o teclado em 320 px (`e2e/keyboard-mobile.spec.ts`).

Uma mudança só pode ser integrada com todos os testes passando. O roteiro manual de validação
(leitor de tela, roteiro eMAG, IA real e Keycloak de produção) está em
[quickstart.md](specs/001-catalogo-ideias-mvp/quickstart.md); o da interface, no
[quickstart da spec 002](specs/002-redesign-interface/quickstart.md).

## Variáveis de ambiente

Toda a configuração vem de variáveis de ambiente; nada nas imagens depende do Compose. O
[.env.example](.env.example) traz os valores de desenvolvimento, comentados.

### Aplicação

| Variável | Padrão | Para que serve |
|----------|--------|----------------|
| `DJANGO_DEBUG` | `false` | modo de depuração; só no desenvolvimento |
| `DJANGO_SECRET_KEY` | — | chave secreta do Django; **obrigatória e única por ambiente** |
| `DJANGO_ALLOWED_HOSTS` | — | nomes pelos quais o backend é acessado |
| `APP_BASE_URL` | — | endereço público da aplicação: links dos e-mails, retorno do login e origem do CSRF |
| `PRIVACY_CONTACT` | vazio | canal do encarregado de dados, mostrado em `/privacidade`; obrigatório fora do desenvolvimento |
| `SESSION_MAX_HOURS` | `8` | duração fixa da sessão, que o uso não prolonga (FR-009) |
| `DATABASE_URL` | — | conexão com o PostgreSQL |
| `REDIS_URL` | — | broker do Celery |

### Anexos

| Variável | Padrão | Para que serve |
|----------|--------|----------------|
| `AWS_S3_ENDPOINT_URL`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_STORAGE_BUCKET_NAME` | — | object storage S3 dos anexos (bucket privado) |
| `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET` | — | credenciais e bucket usados pelos serviços `silo` e `mc` do Compose |
| `ATTACHMENT_MAX_COUNT` | `5` | anexos por ideia |
| `ATTACHMENT_MAX_MB` | `20` | tamanho máximo de PDF ou imagem, em MB |
| `ATTACHMENT_MAX_VIDEO_MB` | `200` | tamanho máximo de vídeo, em MB |
| `DATA_UPLOAD_MAX_MEMORY_SIZE`, `FILE_UPLOAD_MAX_MEMORY_SIZE` | 10 MB | acima disso, o upload vai para disco temporário |

### Login (OIDC)

Todas são obrigatórias, menos a última: **sem elas a aplicação não inicia**.

| Variável | Padrão | Para que serve |
|----------|--------|----------------|
| `OIDC_ALLOWED_DOMAINS` | — | domínios aceitos, separados por vírgula |
| `OIDC_RP_CLIENT_ID`, `OIDC_RP_CLIENT_SECRET` | — | credenciais do cliente no Keycloak |
| `OIDC_ISSUER` | — | emissor dos tokens (endereço público do realm) |
| `OIDC_OP_AUTHORIZATION_ENDPOINT` | — | endereço de login, acessado pelo navegador |
| `OIDC_OP_TOKEN_ENDPOINT`, `OIDC_OP_JWKS_ENDPOINT` | — | endereços acessados pelo backend |
| `OIDC_OP_END_SESSION_ENDPOINT` | — | endereço de saída do Keycloak, aberto pelo navegador; "Sair" encerra também a sessão dele ([ADR 0008](docs/adr/0008-saida-encerra-sessao-keycloak.md)) |
| `LAB_INITIAL_MEMBERS` | vazio | e-mails que recebem o perfil Laboratório ao entrar, em duas situações: no primeiro login da pessoa; e, mesmo já cadastrada e ativa, enquanto o Laboratório não tiver nenhum membro ativo (FR-006). Mantenha só e-mails em uso |

Nenhuma variável dá acesso ao admin: ele vem só do perfil Laboratório
([ADR 0011](docs/adr/0011-admin-do-laboratorio.md)).

No cliente do Keycloak, cadastre os dois endereços de volta, exatamente assim: o do login,
`{APP_BASE_URL}/oidc/callback/` (*Valid redirect URIs*), e o da saída, `{APP_BASE_URL}/?saiu=1`
(*Valid post logout redirect URIs*). Sem o segundo, a saída termina num erro do Keycloak.

### E-mail e retenção

| Variável | Padrão | Para que serve |
|----------|--------|----------------|
| `EMAIL_HOST`, `EMAIL_PORT` | — | servidor SMTP (Mailpit no desenvolvimento) |
| `EMAIL_FROM` | — | remetente dos e-mails |
| `EMAIL_MAX_ATTEMPTS` | `10` | tentativas de envio de cada e-mail |
| `EMAIL_RETENTION_DAYS` | `90` | e-mails enviados, ou nunca entregues, são apagados depois desse prazo (FR-094) |
| `ACCESS_REFUSAL_RETENTION_DAYS` | `90` | recusas de acesso são apagadas depois desse prazo (FR-107) |

### IA

| Variável | Padrão | Para que serve |
|----------|--------|----------------|
| `AI_ENABLED` | `false` | liga o envio à IA; desligada, os pedidos ficam pendentes e nada sai do sistema (FR-105) |
| `AI_PROVIDER_NOTICE` | vazio | quem recebe o conteúdo, mostrado no formulário e em `/privacidade`; obrigatória com a IA ligada |
| `LITELLM_BASE_URL`, `LITELLM_API_KEY` | — | endereço e chave do LiteLLM do TRE (o `ai-stub` no desenvolvimento) |
| `AI_MODEL` | — | modelo configurado no LiteLLM |
| `AI_STRUCTURED_OUTPUTS` | `true` | `true` se o modelo impõe o formato da saída; senão, usa o modo JSON |
| `AI_SUPPORTS_VISION` | `false` | envia imagens anexadas ao modelo |
| `AI_TEMPERATURE` | `0.2` | temperatura do modelo |
| `AI_TIMEOUT_SECONDS` | `120` | tempo máximo de cada chamada |
| `AI_MAX_ATTEMPTS`, `AI_MAX_TIMEOUT_CYCLES`, `AI_RETRY_BACKOFF_MAX_SECONDS` | `5`, `3`, `300` | novas tentativas no Celery |
| `AI_STALE_MINUTES` | `10` | quando uma avaliação parada é recolocada na fila; maior que o tempo máximo e o *backoff* |
| `AI_PDF_MAX_CHARS` | `20000` | texto de PDF enviado à IA |
| `AGNO_TELEMETRY` | `false` | **nunca remover**: desliga a telemetria do Agno |
| `STUB_SLOW_SECONDS` | `150` | só no `ai-stub`: quanto dura `[ai:slow]` |

Não defina `OPENAI_API_KEY`: a IA só é acessada pelo LiteLLM.

O prompt não é uma variável. O Laboratório o edita em `/admin/`, "Versões do prompt", e uma parte fixa, no
código, é enviada sempre. Teste um prompt novo fora da produção antes de usá-lo: cenário 10 do
[quickstart](specs/001-catalogo-ideias-mvp/quickstart.md).

## Como configurar o login

O Keycloak do TRE-PI é o único provedor aceito (FR-108,
[ADR 0007](docs/adr/0007-login-somente-keycloak.md)). O cliente do Castanha segue o padrão dos
demais clientes web do realm ([ADR 0009](docs/adr/0009-padrao-keycloak-tre-pi.md)).

1. No realm `TRE-PI`, a TI cria o cliente OpenID Connect `castanha`: *confidential* (*Client Id and
   Secret*), só *Standard flow*, PKCE `S256`, *Front channel logout* ligado e os escopos padrão do
   realm, como os outros clientes. Endereços de volta, exatamente assim:
   - *Valid redirect URIs*: `<APP_BASE_URL>/oidc/callback/`;
   - *Valid post logout redirect URIs*: `<APP_BASE_URL>/?saiu=1`.
2. Configure. Em produção:

   ```dotenv
   APP_BASE_URL=https://castanha.tre-pi.jus.br
   OIDC_ALLOWED_DOMAINS=tre-pi.jus.br
   OIDC_RP_CLIENT_ID=castanha
   OIDC_RP_CLIENT_SECRET=<segredo do cliente>
   OIDC_ISSUER=https://keycloak.tre-pi.jus.br/realms/TRE-PI
   OIDC_OP_AUTHORIZATION_ENDPOINT=https://keycloak.tre-pi.jus.br/realms/TRE-PI/protocol/openid-connect/auth
   OIDC_OP_TOKEN_ENDPOINT=https://keycloak.tre-pi.jus.br/realms/TRE-PI/protocol/openid-connect/token
   OIDC_OP_JWKS_ENDPOINT=https://keycloak.tre-pi.jus.br/realms/TRE-PI/protocol/openid-connect/certs
   OIDC_OP_END_SESSION_ENDPOINT=https://keycloak.tre-pi.jus.br/realms/TRE-PI/protocol/openid-connect/logout
   ```

   Os endereços de autorização e de saída são abertos pelo navegador; os de token e JWKS, pelo
   backend, que precisa alcançá-los. O `OIDC_ISSUER` precisa ser igual ao `iss` dos tokens.

O que o Keycloak do TRE-PI envia e como o Castanha trata:

- **CPF, vínculo com o TRE e outros dados do perfil** vêm no ID token, porque o escopo `profile` do
  realm tem os mapeadores `cpf` e `vinculoTre`. O Castanha não os copia para o cadastro, não os
  mostra, não os envia a outro serviço nem os escreve em logs. Eles ficam só no ID token guardado na
  sessão, para a saída, e somem com ela (FR-111).
- **O e-mail pode ser alterado pela própria pessoa** no Keycloak. É risco aceito: no acesso seguinte,
  o cadastro passa a usar o novo e-mail, e cada troca fica registrada, só com a pessoa e a data e
  hora, em "Trocas de e-mail" no admin (FR-102).

### Keycloak local

O Keycloak do Compose importa o realm `TRE-PI` de
[infra/keycloak/tre-pi-realm.json](infra/keycloak/tre-pi-realm.json), que imita o de produção no que
afeta o Castanha (research R2, "Keycloak local imitando a produção"):

- os mesmos escopos padrão e opcionais do cliente, com `cpf` e `vinculoTre` no `profile`;
- os seis usuários de desenvolvimento com `cpf` e `vinculoTre` fictícios (CPFs com dígito
  verificador inválido, que nunca são de uma pessoa real);
- e-mail editável pelo usuário, "Esqueci minha senha" ligado, com os e-mails no Mailpit;
- sessões e tokens com os valores de produção (*SSO Session Idle* 30 min, *SSO Session Max* 10 h,
  tokens de 10 min, RS256);
- domínio fictício `tre-pi.example`.

Não reproduz o LDAP, o segundo fator (DUO) nem os escopos de papéis de outros sistemas.
`tests/unit/test_keycloak_realm.py` confere o arquivo contra esses valores.

Para testar uma troca de e-mail: entre em http://localhost:8180/realms/TRE-PI/account como
`servidor1`, altere o e-mail para outro `@tre-pi.example` livre e entre de novo no Castanha.

O Keycloak só importa o realm quando ele ainda não existe. Depois de mudar o arquivo, recrie o
contêiner: `docker compose up -d --force-recreate keycloak`.

Antes de usar em produção, siga o cenário 11, "Keycloak de produção", do
[quickstart](specs/001-catalogo-ideias-mvp/quickstart.md).

## Arquivos de terceiros no admin

A tela do prompt usa dois pacotes guardados no repositório, em
`backend/apps/ai_evaluation/static/admin/ai_evaluation/`, sem npm nem pedido a outro endereço:

| Pacote | Versão | Licença |
|--------|--------|---------|
| EasyMDE (inclui o CodeMirror 5) | 2.21.0 | MIT |
| Font Awesome Free, estilo *solid* | 7.3.1 | CC BY 4.0 (ícones), OFL 1.1 (fonte) e MIT (código) |

A origem e o SHA-256 de cada arquivo estão em
[VENDOR.md](backend/apps/ai_evaluation/static/admin/ai_evaluation/VENDOR.md), e as licenças, na mesma pasta.

**Antes de cada publicação do sistema**, quem o mantém confere os avisos de segurança, porque nenhuma
ferramenta do projeto faz isso por estes arquivos:

1. Procure avisos para as versões acima no [GitHub Advisory Database](https://github.com/advisories), por
   `easymde`, `codemirror` e `fontawesome-free`, e nas notas de versão do
   [EasyMDE](https://github.com/Ionaru/easy-markdown-editor/releases) e do
   [Font Awesome](https://github.com/FortAwesome/Font-Awesome/releases).
2. Se nenhum aviso afetar o uso feito aqui, não há o que trocar.
3. Se algum afetar, baixe do npm o pacote da versão corrigida, pelo endereço de `VENDOR.md` com o novo número,
   e troque só os arquivos listados ali, mantendo as pastas `css/` e `webfonts/`. Troque também a licença, se
   mudou.
4. Atualize a versão, a origem e os SHA-256 em `VENDOR.md` e confira, dentro da pasta, com `sha256sum -c`.
   Atualize a tabela acima.
5. Reconstrua as imagens e rode os testes do backend e o E2E (`e2e/admin-prompt.spec.ts` confere os pedidos
   externos, o teclado, o contraste e o campo sem o script).

## Antes de ir para produção

Os portões de implantação (IA real aprovada pelo Laboratório, garantias do provedor externo,
canal do encarregado de dados, cliente no Keycloak do TRE-PI, aceite da TI) estão em
[tasks.md](specs/001-catalogo-ideias-mvp/tasks.md), "Portões de implantação". Não é preciso
confirmar que ninguém altera o próprio e-mail no Keycloak: isso é risco aceito
([ADR 0009](docs/adr/0009-padrao-keycloak-tre-pi.md)).

Além deles, a produção precisa entregar os arquivos estáticos do admin e do editor do prompt
(`/static/admin/`), na forma definida no deploy ("Condições para a implantação" da
[spec 001](specs/001-catalogo-ideias-mvp/spec.md)). Confira também os avisos de segurança dos
[arquivos de terceiros](#arquivos-de-terceiros-no-admin).

## Documentação

- [docs/adr/](docs/adr/): decisões de arquitetura.
- [docs/incidentes.md](docs/incidentes.md): incidentes de segurança e de dados pessoais, e o passo a
  passo do Laboratório no admin e da TI na configuração.
- [docs/validacao-mvp.md](docs/validacao-mvp.md): resultado dos cenários de validação.
- [docs/validacao-redesign.md](docs/validacao-redesign.md): suítes, medidas e aprovação de cada tela da
  interface.
- [specs/001-catalogo-ideias-mvp/](specs/001-catalogo-ideias-mvp/): especificação, plano, modelo de
  dados, contratos da API e roteiro de validação.
- [specs/002-redesign-interface/](specs/002-redesign-interface/): especificação, plano, contrato da
  interface e diferenças decididas em relação ao modelo visual.
- [specs/003-admin-prompt-ia/](specs/003-admin-prompt-ia/): especificação, plano, contrato e roteiro de
  validação do admin do Laboratório e do prompt da IA editável.
