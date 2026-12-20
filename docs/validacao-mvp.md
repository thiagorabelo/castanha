# Validação do MVP — Catálogo de Ideias de Inovação

**Data**: 2026-12-20 · **Roteiro**: [quickstart.md](../specs/001-catalogo-ideias-mvp/quickstart.md),
cenários 1 a 9 e a parte do Keycloak local do 11 (tarefa T151) · **Ambiente**: Docker Compose local,
Keycloak do Compose (`OIDC_PROVIDER=keycloak`, domínio `tre-pi.example`), `ai-stub` no lugar do
LiteLLM, Mailpit.

## Resultado

| Situação | Quantidade |
|----------|-----------:|
| ✅ Aprovado, com execução nesta validação ou por teste automatizado indicado | todos os passos automatizáveis |
| 👤 Depende de verificação humana (leitor de tela e roteiro eMAG) | 2 passos, [abaixo](#o-que-exige-verificação-humana) |
| ⏭️ Não executado à mão por destruir dados do ambiente de desenvolvimento; coberto por teste automatizado | 4 passos |
| ❌ Reprovado | nenhum |

Há duas observações menores de português no painel e na validação genérica da API, sem impedir o
uso ([Observações](#observações)).

### Suítes automatizadas

| Suíte | Comando | Resultado |
|-------|---------|-----------|
| Backend inteiro | `docker compose run --rm backend pytest` | 1346 passaram |
| Anonimato (SC-006) | `pytest tests/anonymity` | 166 passaram, inclusive a cobertura de todas as rotas do OpenAPI |
| Contrato da API | `pytest tests/contract` | todos passaram, inclusive OpenAPI × contracts/api.md |
| Desempenho com 5.000 ideias (SC-009) | `pytest tests/performance -k catalog` | 9 passaram: busca, ordenação e filtro abaixo de 300 ms no backend, com o índice GIN |
| Login (`-k oidc`) | `pytest -k oidc` | 87 passaram, com as regras dos dois provedores |
| Privacidade (`-k "ai_payload or notification_retention or access_refusal_retention or log_privacy"`) | | 25 passaram |
| Vitest | `docker compose --profile test run --rm frontend-test` | 163 passaram (16 arquivos) |
| E2E + axe | `docker compose --profile test run --rm e2e` | 22 passaram, em duas rodadas completas seguidas |

Uma rodada completa da E2E iniciada segundos depois de recriar o contêiner `backend` teve 2 falhas
em `a11y.spec.ts`. Sozinho o arquivo passou (6 de 6), e as duas rodadas completas seguintes
passaram inteiras (22 de 22). A causa provável é o backend ainda subindo; se voltar a acontecer com
o ambiente estável, investigar como instabilidade.

## Cenários

Legenda: **Executado** = feito nesta validação contra o ambiente no ar; **Automatizado** = coberto por
teste que passou nesta data.

### 1. Cadastro e IA (US1)

Os passos com a IA foram feitos com `AI_ENABLED=true` aplicado só aos contêineres `backend`,
`worker`, `worker-ai` e `beat`, por um arquivo de override temporário, sem mudar o `.env`. Ao final,
o ambiente voltou ao `.env` (IA desligada).

| Passo | Resultado | Como |
|-------|-----------|------|
| 1.1 Rascunho com PDF e a caixa da IA marcada | ✅ | Executado: aparece como Rascunho na hora. |
| 1.2 Avaliação pronta e e-mail | ✅ | Executado: três notas de 0 a 5, sugestões e o aviso "apenas uma orientação"; e-mail "Avaliação da IA pronta" no Mailpit. axe sem violações na tela com a avaliação concluída. |
| 1.3 Avaliação de versão anterior e novo envio | ✅ | Executado: após editar sem a caixa, a tela marca "versão anterior"; o botão "Enviar de novo para a IA" gera uma nova avaliação, sem a marca. O cancelamento com a IA desligada é coberto por `tests/contract/test_ideas_api.py` e `tests/integration/test_ai_evaluation.py`. |
| 1.4 `[ai:fail]` e `[ai:unavailable]` | ✅ | Executado: `[ai:fail]` mostra "A avaliação falhou" e "Tentar de novo"; a ideia é publicada ("Em avaliação") e a nova tentativa continua; axe sem violações. `[ai:unavailable]` ficou `PENDING`, sem falhar. |
| 1.5 PNG com conteúdo HTML | ✅ | Executado (`a11y.spec.ts`) e automatizado (`us1-idea.spec.ts`): recusado com a lista de formatos. |
| 1.6 Download por `servidor2` | ✅ | Executado: nome `anexo-f5c30254.pdf`; `Content-Disposition: attachment`, `Content-Type: application/pdf`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; sandbox`, `Cache-Control: private, no-store`. O PDF enviado tinha `Author` e `Producer`; o baixado não tem `/Info` nem XMP. |
| 1.7 Avisos do formulário | ✅ | Executado: aviso de dados pessoais visível sem clique, também nos anexos; aviso de metadados ao escolher vídeo. |
| 1.8 PDF com senha e imagem truncada | ✅ | Automatizado: `tests/contract/test_attachments_api.py` e `tests/unit/test_metadata_stripping.py` (`422 metadata_not_removable`, nada gravado). |
| 1.9 PDF assinado, anotações e foto com EXIF | ✅ | Automatizado: mesmos arquivos de teste (aviso `SIGNATURE_REMOVED`, sem assinatura, autor de anotação nem EXIF). |

### 2. Votação (US2)

| Passo | Resultado | Como |
|-------|-----------|------|
| 2.1–2.3 Voto em menos de 1 s, troca de voto, autor e Laboratório sem votação | ✅ | Automatizado: `us2-vote.spec.ts` (mede o 1 s) e `tests/contract/test_votes_api.py`. |
| 2.4 Teclado | ✅ | Automatizado: `us2-vote.spec.ts`, só com teclado. |
| 2.4 Leitor de tela | 👤 | NVDA ou Orca anunciando "4 estrelas, selecionado" e o novo resultado. |
| 2.5 Ex-membro do Laboratório | ✅ | Automatizado: `tests/unit/test_vote_policy.py`, `tests/integration/test_vote_service.py`, `tests/contract/test_votes_api.py` (`403 former_lab_cannot_vote`). |
| 2.6 `ti1` não vota | ✅ | Automatizado: `tests/contract/test_votes_api.py` (`403 emergency_admin_cannot_vote`). |

### 3. Comentários (US3)

| Passo | Resultado | Como |
|-------|-----------|------|
| 3.1–3.3 | ✅ | Automatizado: `us3-comments.spec.ts` (e-mails no Mailpit sem o nome do autor da ideia, resposta sem selo, autor sem e-mail do próprio comentário) e `tests/anonymity/test_comments.py`. |

### 4. Catálogo e busca FTS (US4, SC-009)

| Passo | Resultado | Como |
|-------|-----------|------|
| 4.1–4.5 | ✅ | Automatizado: `us4-catalog.spec.ts` (acentos, plural, prefixo, AND, nome do autor não encontrado, stopword, ordenação e filtro) e `tests/integration/test_search_fts.py`. |
| 4.6 Desempenho | ✅ | Automatizado: `tests/performance` semeia 5.000 ideias com `seed_ideas` no banco de testes; abaixo de 300 ms e com o índice GIN no `EXPLAIN`. |

### 5. Curadoria (US5)

| Passo | Resultado | Como |
|-------|-----------|------|
| 5.1–5.7 | ✅ | Automatizado: `us5-curation.spec.ts` (encerrar com confirmação, e-mail, desfazer com justificativa, nada mais a desfazer, ocultar comentário com e sem justificativa, conceder Gestão, último membro protegido, ideia oculta sem mudança de status e anexo com 404 para terceiros). |

### 6. Painel da Gestão (US6)

| Passo | Resultado | Como |
|-------|-----------|------|
| 6.1–6.6 | ✅ | Automatizado: `us6-dashboard.spec.ts` e `tests/contract/test_dashboard_api.py`, `test_prioritization_api.py`. |

### 7. Anonimato e LGPD

| Passo | Resultado | Como |
|-------|-----------|------|
| `pytest tests/anonymity` | ✅ | 166 passaram. |
| `pytest tests/contract -k ai_payload` | ✅ | Payload no `ai-stub` sem dados de usuários. |
| Revisão de rede como `servidor2` | ✅ | Executado com captura automática de todas as respostas da API (15) ao buscar, abrir, comentar e votar numa ideia "Em avaliação" de `servidor1`: nenhuma traz o nome, o login, o e-mail ou o id do autor. Nas listas, outras ideias de `servidor1` aparecem com o autor só quando já reveladas, como manda a matriz do contrato. |
| Retenção de e-mails e de recusas | ✅ | `-k notification_retention` e `-k access_refusal_retention` passaram. |
| Arquivo apagado com o rascunho | ✅ | Automatizado: `tests/integration/test_storage_cleanup.py`, contra o Silo do Compose. |
| Privacidade no rodapé e em `/privacidade` | ✅ | Automatizado: `privacy.spec.ts`; executado em `a11y.spec.ts`. |
| Lembrete ao Laboratório (FR-063) | ✅ | Automatizado: `us5-curation.spec.ts` e `comments.spec.ts`. |
| IA desligada e religada (FR-105) | ✅ | Executado: um pedido feito às 19:38 com a IA desligada ficou pendente, sem envio; religada a IA, foi concluído às 19:49 pelo job de recuperação. |
| Provedor externo informado | ✅ | Executado: o formulário mostrou o texto de `AI_PROVIDER_NOTICE`. |
| `docs/incidentes.md` | ✅ | Existe e cobre conter, registrar e comunicar. |
| `-k log_privacy` | ✅ | Passou. |

### 8. Acessibilidade (SC-010)

| Passo | Resultado | Como |
|-------|-----------|------|
| axe em todas as telas | ✅ | `a11y.spec.ts` (T147): telas públicas e as quatro recusas de acesso, página inexistente, catálogo com e sem resultados, minhas ideias, formulário vazio, com erros e com vídeo, recusa de arquivo pelo servidor, rascunho, avaliação pedida, ideia inexistente, página restrita, sessão encerrada, votação, comentários com erro, curadoria e seus diálogos (com os erros de justificativa), perfis e seu diálogo, painel com erro de período e painel de emergência. O diálogo "Priorizar a ideia?" é verificado em `us6-dashboard.spec.ts`. As telas da avaliação concluída e da que falhou foram verificadas nesta validação (cenário 1). |
| Teclado | ✅ | Automatizado: jornadas só com teclado em `us1` a `us5` e o "pular para o conteúdo" em `privacy.spec.ts`. |
| Roteiro manual eMAG | 👤 | Ver abaixo. |

### 9. Painel de emergência (FR-007)

| Passo | Resultado | Como |
|-------|-----------|------|
| 9.1 Sem sessão | ✅ | Executado: `/admin/` → `/admin/login/` → `/oidc/authenticate/` → Keycloak, sem formulário de senha. |
| 9.2 Servidor, Laboratório e Gestão | ✅ | Automatizado: `tests/anonymity/test_admin_access.py` (403). |
| 9.3 `ti1` vê o autor só no painel | ✅ | Automatizado: `tests/anonymity/test_admin_access.py` e a suíte de anonimato com `emergency` como terceiro. |
| 9.4 Alterar voto, com registro | ✅ | Automatizado: `tests/integration/test_emergency_admin.py` (média e contagem corretas, `LogEntry` somente leitura). |
| 9.5 Desativar `servidor2` | ⏭️ | Automatizado: `tests/integration/test_session.py` (401 no próximo pedido, limite de 8 horas) e `tests/integration/test_oidc_login.py` (entrada recusada com `motivo=desativado`). Não executado à mão para não desativar o usuário usado pela E2E. |
| 9.6 "Eliminar dados pessoais" em `gestor1` | ⏭️ | Automatizado: `tests/integration/test_erase_personal_data.py`. Não executado à mão: é irreversível e impediria `gestor1` de entrar de novo, quebrando a E2E do painel da Gestão. |
| 9.7 Retirar `ti1` da configuração | ⏭️ | Automatizado: `tests/anonymity/test_admin_access.py` (perda de acesso ao sair da configuração). |
| 9.8 "Sair" do painel | ✅ | Automatizado: `tests/anonymity/test_admin_access.py` (leva a `/saida`). |
| Telas do painel | ✅ | Executado: axe sem violações no índice, listas e formulário. |

### 11. Login, recusa e saída (Keycloak local)

| Passo | Resultado | Como |
|-------|-----------|------|
| 11.1 `externo1` recusado, "Entrar com outra conta" | ✅ | Automatizado: `access.spec.ts`. |
| 11.2 Recusa no painel, sem usuário | ✅ | Executado: as recusas guardam só `email` e `created_at`, e não existe usuário `externo1`. |
| 11.3 Conta recriada no Keycloak e "Liberar e-mail" | ⏭️ | Automatizado: `tests/integration/test_oidc_identity.py` (mesmo e-mail com outro `sub` é recusado, sem segundo usuário) e `tests/integration/test_release_email.py`. Não executado à mão: exige excluir `servidor2` do realm e desativar o cadastro antigo. |
| 11.4 "Sair" e voltar sem senha | ✅ | Automatizado: `access.spec.ts`. |
| 11.5 Sem `OIDC_ALLOWED_DOMAINS` ou `OIDC_PROVIDER` | ✅ | Executado: `manage.py check` recusa iniciar com "Defina a variável de ambiente OIDC_ALLOWED_DOMAINS." e "Defina a variável de ambiente OIDC_PROVIDER como 'keycloak' ou 'google'." |
| 11.6 `pytest -k oidc` | ✅ | 87 passaram. |

O "Google real" do cenário 11 e a IA real do cenário 10 ficam para homologação, como prevê o
quickstart.

## Português do Brasil (FR-092)

| Onde | Resultado |
|------|-----------|
| Telas | ✅ Todas as telas visitadas em `a11y.spec.ts` estão em português; `index.html` declara `lang="pt-BR"`. |
| E-mails | ✅ Os seis tipos enviados (avaliação pronta, novo comentário, nova resposta, mudança de status, priorizada pela Gestão, conteúdo ocultado) foram lidos no Mailpit: assunto e corpo em português. |
| Mensagens de erro | ✅ As mensagens de regra da API (`409`, `403`, `404`, `401`) e as das telas estão em português. Ver a observação 1. |
| Painel de emergência | ✅ `LANGUAGE_CODE = "pt-br"`; textos próprios e do Django admin em português. Ver a observação 2. |

## Observações

1. **Validação genérica da API (422)**: a mensagem cita o nome técnico do campo, como em
   "Confira os dados: justification.". As telas validam antes de enviar, então em uso normal ela não
   aparece. Sugestão: trocar os nomes dos campos por rótulos em português em `config/api.py`.
2. **Painel de emergência**: o Django 5.2 não traduz o rótulo "Filter by" da navegação por data
   (lido por leitor de tela nas listas de ideias e de registros). Sugestão: sobrescrever
   `admin/date_hierarchy.html` com o texto em português.
3. **Lint do backend**: `ruff check` aponta 4 problemas anteriores a esta fase, em
   `apps/ideas/api.py` (ordem dos imports), `apps/ideas/management/commands/seed_ideas.py` (2) e
   `tests/integration/test_search_fts.py` (linha longa).

## O que exige verificação humana

1. **Leitor de tela** (cenário 2.4 e roteiro eMAG): com NVDA ou Orca, votar e conferir o anúncio
   "4 estrelas, selecionado" e do novo resultado; conferir o anúncio das mensagens de erro e de
   sucesso nos formulários e diálogos.
2. **Roteiro manual eMAG** (cenário 8): navegação completa só com o teclado, com foco visível e
   ordem lógica; contraste; textos alternativos. O axe e as jornadas por teclado não substituem essa
   leitura.

Também ficam fora desta validação, por dependerem de outro ambiente: a IA real (cenário 10) e o
Google real (cenário 11), em homologação, antes de ligar cada um em produção.
