# Castanha

Sistema interno do Cajuína LAB, o Laboratório de Inovação do TRE-PI. Toda ideia nasce de uma
semente: nele, servidores do TRE-PI cadastram suas ideias de inovação, recebem, se pedirem, uma
orientação da IA, e a comunidade vota e comenta. Durante a votação, ninguém além do Laboratório vê
o autor. O Laboratório faz a curadoria e a moderação, e a Gestão acompanha um painel e prioriza
ideias.

- Especificação, plano e decisões: [specs/001-catalogo-ideias-mvp/](specs/001-catalogo-ideias-mvp/)
- Registros de arquitetura: [docs/adr/](docs/adr/)
- Procedimento de incidentes e uso do painel de emergência: [docs/incidentes.md](docs/incidentes.md)
- Resultado da validação do MVP: [docs/validacao-mvp.md](docs/validacao-mvp.md)

## Visão geral

| Parte | Tecnologia | Onde |
|-------|------------|------|
| API REST (`/api/v1`) | Django 5.2 + Django Ninja, Python 3.14 | `backend/` |
| Interface | Angular 21 + Tailwind, servida por nginx na mesma origem | `frontend/` |
| Banco e busca | PostgreSQL 18, com full-text search nativo ([ADR 0001](docs/adr/0001-busca-postgresql-fts.md)) | serviço `db` |
| Tarefas assíncronas | Celery + Redis: IA (fila `ai`), e-mails e limpezas (fila `celery`) | `worker`, `worker-ai`, `beat` |
| Anexos | object storage S3 (Silo), entregues só pelo backend ([ADR 0003](docs/adr/0003-entrega-de-anexos-pelo-backend.md)) | `silo`, `mc` |
| Login | OIDC, Keycloak ou Google Workspace ([ADR 0002](docs/adr/0002-sessao-oidc-backend.md)) | `keycloak` no desenvolvimento |
| IA | Agno, ligado só ao LiteLLM do TRE ([ADR 0005](docs/adr/0005-agno-litellm.md)) | `ai-stub` no desenvolvimento |
| Painel de emergência da TI | Django admin em `/admin/` ([ADR 0006](docs/adr/0006-painel-de-emergencia.md)) | `backend/config/admin_site.py` |

O anonimato do autor é decidido por uma única política, verificada por uma suíte própria
([ADR 0004](docs/adr/0004-politica-de-anonimato.md)).

```text
backend/apps/   accounts, ideas, attachments, ai_evaluation, community, curation, dashboard,
                notifications (um app Django por domínio)
backend/tests/  unit, integration, contract, anonymity, performance
frontend/src/   app/core, app/shared, app/features/<tela>
frontend/e2e/   jornadas Playwright e verificação de acessibilidade (axe)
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
| http://localhost:8080/admin/ | painel de emergência (só para `EMERGENCY_ADMIN_USERS`) |
| http://localhost:8180 | Keycloak de desenvolvimento (console: `admin` / `admin`) |
| http://localhost:8025 | Mailpit, com os e-mails enviados |
| http://localhost:9001 | console do Silo |

Usuários do realm de desenvolvimento (a senha é o próprio nome do usuário; e-mail
`<usuário>@tre-pi.example`):

| Usuário | Papel no ambiente de desenvolvimento |
|---------|--------------------------------------|
| `lab1` | primeiro membro do Laboratório (`LAB_INITIAL_MEMBERS`) |
| `gestor1` | recebe o perfil Gestão pela tela de perfis |
| `servidor1`, `servidor2` | servidores comuns |
| `ti1` | acesso ao painel de emergência (`EMERGENCY_ADMIN_USERS`) |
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

Uma mudança só pode ser integrada com todos os testes passando. O roteiro manual de validação
(leitor de tela, roteiro eMAG, IA real e Google real) está em
[quickstart.md](specs/001-catalogo-ideias-mvp/quickstart.md).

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

| Variável | Padrão | Para que serve |
|----------|--------|----------------|
| `OIDC_PROVIDER` | — | `keycloak` ou `google`; **sem ela a aplicação não inicia** |
| `OIDC_ALLOWED_DOMAINS` | — | domínios aceitos, separados por vírgula; **sem ela a aplicação não inicia** |
| `OIDC_RP_CLIENT_ID`, `OIDC_RP_CLIENT_SECRET` | — | credenciais do cliente no provedor |
| `OIDC_ISSUER` | — | só Keycloak: emissor dos tokens (endereço público do realm) |
| `OIDC_OP_AUTHORIZATION_ENDPOINT` | — | só Keycloak: endereço de login, acessado pelo navegador |
| `OIDC_OP_TOKEN_ENDPOINT`, `OIDC_OP_JWKS_ENDPOINT` | — | só Keycloak: endereços acessados pelo backend |
| `LAB_INITIAL_MEMBERS` | vazio | e-mails que entram no Laboratório no primeiro login (FR-006) |
| `EMERGENCY_ADMIN_USERS` | vazio | e-mails com acesso ao painel de emergência; vazio = ninguém (FR-007) |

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

## Como configurar cada provedor de login

Use um único provedor por ambiente. A troca é livre enquanto não há usuários reais; depois, exige
migrar o `oidc_sub` (FR-108, fora do MVP). Em qualquer provedor, o endereço de retorno é
`<APP_BASE_URL>/oidc/callback/`.

### Keycloak

1. No realm do TRE-PI, crie um cliente OpenID Connect *confidential* (Client authentication ligado,
   Standard flow ligado), com o redirect URI `<APP_BASE_URL>/oidc/callback/` e web origin
   `<APP_BASE_URL>`.
2. Confirme que o realm **não** deixa a pessoa alterar o próprio e-mail: ele define quem entra no
   Laboratório e no painel de emergência.
3. Configure:

   ```dotenv
   OIDC_PROVIDER=keycloak
   OIDC_ALLOWED_DOMAINS=tre-pi.jus.br
   OIDC_RP_CLIENT_ID=<id do cliente>
   OIDC_RP_CLIENT_SECRET=<segredo do cliente>
   OIDC_ISSUER=https://<keycloak>/realms/<realm>
   OIDC_OP_AUTHORIZATION_ENDPOINT=https://<keycloak>/realms/<realm>/protocol/openid-connect/auth
   OIDC_OP_TOKEN_ENDPOINT=https://<keycloak>/realms/<realm>/protocol/openid-connect/token
   OIDC_OP_JWKS_ENDPOINT=https://<keycloak>/realms/<realm>/protocol/openid-connect/certs
   ```

   O endereço de autorização é aberto pelo navegador; os de token e JWKS, pelo backend, e podem usar
   um nome interno. O `OIDC_ISSUER` precisa ser igual ao `iss` dos tokens.

O Keycloak do Compose já vem com o realm `TRE-PI` importado de `infra/keycloak/` e com o domínio
fictício `tre-pi.example`.

### Google Workspace

1. No Google Cloud, num projeto da organização do TRE, configure a tela de consentimento como
   **"Interno"**, só com os escopos `openid`, `email` e `profile`.
2. Crie um cliente OAuth do tipo "Aplicativo da Web", com o redirect URI
   `<APP_BASE_URL>/oidc/callback/`.
3. Configure (os endereços do Google são fixos no código e não se configuram):

   ```dotenv
   OIDC_PROVIDER=google
   OIDC_ALLOWED_DOMAINS=tre-pi.jus.br
   OIDC_RP_CLIENT_ID=<id do cliente>.apps.googleusercontent.com
   OIDC_RP_CLIENT_SECRET=<segredo do cliente>
   ```

4. O backend precisa de saída HTTPS para `oauth2.googleapis.com` e `www.googleapis.com`.

O Castanha confere `hd`, o domínio do e-mail e `email_verified`. Com o consentimento "Interno",
contas de fora da organização são barradas pelo próprio Google e não aparecem nas recusas do painel
de emergência. Antes de usar em produção, siga o cenário 11, "Google real", do
[quickstart](specs/001-catalogo-ideias-mvp/quickstart.md).

## Antes de ir para produção

Os portões de implantação (IA real aprovada pelo Laboratório, garantias do provedor externo,
canal do encarregado de dados, provedor de login definido, aceite da TI) estão em
[tasks.md](specs/001-catalogo-ideias-mvp/tasks.md), "Portões de implantação".

## Documentação

- [docs/adr/](docs/adr/): decisões de arquitetura.
- [docs/incidentes.md](docs/incidentes.md): incidentes de segurança e de dados pessoais, e o passo a
  passo da TI no painel de emergência.
- [docs/validacao-mvp.md](docs/validacao-mvp.md): resultado dos cenários de validação.
- [specs/001-catalogo-ideias-mvp/](specs/001-catalogo-ideias-mvp/): especificação, plano, modelo de
  dados, contratos da API e roteiro de validação.
