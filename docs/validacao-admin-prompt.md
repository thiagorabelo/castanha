# Validação do admin do Laboratório e do prompt da IA editável

Resultados da funcionalidade 003. O roteiro está no
[quickstart](../specs/003-admin-prompt-ia/quickstart.md), e as tarefas, em
[tasks.md](../specs/003-admin-prompt-ia/tasks.md), T578 a T585.

**Situação**: T578 a T582 e T585 concluídas, sem defeito que impeça a entrega.
Os testes manuais de SC-304 e SC-309 ficaram fora do escopo.

**Data**: 2026-12-30 · **Commit**: `2f7c08e` (T578 a T582) e `c125fd4` (T585) · **Ambiente**: Docker Compose local

## Suítes automáticas (T578 e T585)

| Suíte | Primeira execução (T578) | Execução final (T585) |
|-------|--------------------------|-----------------------|
| Backend (`pytest`) | 1483 passaram em 1 min 48 s | 1485 passaram, em grupos com bancos separados |
| Anonimato (`pytest tests/anonymity`) | 176 passaram | 176 passaram |
| `ruff check` e `ruff format --check` | **falhou ao iniciar**, por permissão na pasta de cache; com `--no-cache`, sem erros (177 arquivos) | sem erros, com `--no-cache` (177 arquivos) |
| `makemigrations --check --dry-run` | nenhuma mudança | nenhuma mudança |
| Vitest | 391 passaram (28 arquivos) | 391 passaram (28 arquivos) |
| `npm run lint` | sem erros | sem erros |
| `npm run format:check` | sem erros | sem erros |
| E2E + axe | 70 passaram em 4 min 36 s | 70 passaram em 4 min 48 s |

**Falha do `ruff`**: os dois comandos do `CLAUDE.md` pararam com `Permission denied` em `/app/.ruff_cache`, antes
de conferir o código. O contêiner roda com o usuário 10001, que não pode escrever na pasta `backend/` montada do
computador. Não é defeito do código. As permissões não foram alteradas; os comandos passaram com `--no-cache`. O
`pytest` dá um aviso pela mesma causa (`.pytest_cache`), sem efeito nos testes.

## Critérios de sucesso

A medição é a do quickstart; aqui só se acrescenta "(manual)" em SC-304 e SC-309, que não foram
medidos. Resultados da primeira execução,
confirmados na T585 pelas suítes automáticas; os cenários do quickstart não foram repetidos.

| Critério | Medição | Resultado |
|----------|---------|-----------|
| SC-301 | `anonymity/test_admin_access.py`; cenário 1 | atendido |
| SC-302 | `tests/anonymity`, pasta inteira; cenários 1 e 2 | atendido |
| SC-303 | `integration/test_admin.py` e `test_prompt_admin.py`; cenários 2 e 4 | atendido |
| SC-304 | cenário 4, passo 8, com o tempo anotado (manual) | não medido: fora do escopo |
| SC-305 | `integration/test_ai_evaluation.py` e `test_prompt_migration.py`; cenário 4 | atendido |
| SC-306 | `contract/test_ai_payload.py` e `unit/test_ai_client.py` | atendido |
| SC-307 | cenário 7 | atendido |
| SC-308 | `e2e/admin-prompt.spec.ts`; cenário 4 | atendido |
| SC-309 | cenário 8 (manual) | não medido: fora do escopo |

## Cenários do quickstart

| Cenário | Tarefa | Resultado |
|---------|--------|-----------|
| 1. Acesso | T579 | passou |
| 2. Votos | T579 | passou, com a observação 1 |
| 3. Laboratório sem membro ativo | T579 | passou, com a observação 1 |
| 4. Prompt, menos o passo 8 | T580 | passou, com a observação 2 |
| 5. Edição simultânea | T580 | passou |
| 6. Textos | T581 | passou |
| 7. Nome antigo | T581 | passou |

Os cenários 1 a 6 foram executados por roteiro no navegador (Playwright), contra o ambiente no ar, e não por uma
pessoa.

**O que foi visto**

- **Cenário 1**: sem sessão, login institucional; `servidor1`, `gestor1` e `ti1`, `403`; `lab1`, `200`, com o
  título "Admin" e sem faixa. `ti1` votou numa ideia de `servidor1` e não recebeu o autor, na página nem na API.
- **Cenário 2**: com o voto alterado de 2 para 5, a média foi de 2,0 a 5,0, com 1 voto; apagado, ficou sem média
  e com 0 votos. O registro mostra "Modificar" e "Remoção". A API não dá notas individuais a `lab1`.
- **Cenário 3**: `lab1` se desativou sem erro e a entrada seguinte foi recusada (`desativado`). `servidor1` recebeu
  o perfil ao entrar, com a concessão feita por "Sistema", e reativou `lab1`.
- **Cenário 4**: as avaliações registraram a versão ativa em cada momento. As quatro recusas de salvamento testadas
  aqui e no cenário 5 mantiveram o texto. Não houve pedido a outro endereço. Excluída a versão, a avaliação ficou
  com "—". O `ai-stub` recebeu só o texto da versão ativa, com `$$` e `{x}` intactos, a parte fixa, o título e a
  descrição.
- **Cenário 5**: o aviso apareceu nos dois casos, com o texto mantido, e o segundo salvamento criou a versão.
- **Cenário 6**: `cadastro` foi provocado com uma conta fictícia recriada no Keycloak; `falha`, com uma resposta de
  erro do login; `desativado`, no cenário 3. Os textos de privacidade e do cadastro de ideia seguem o contrato.

**Falhas durante a execução**: três passos falharam na primeira vez, e todos passaram depois de corrigido
o roteiro, sem mudança no sistema.

| Passo | Causa |
|-------|-------|
| 2.2, abrir o voto | o voto estava na segunda página da lista (observação 1) |
| 3.3, ver a concessão | a concessão não estava na primeira página da lista (observação 1). As duas tentativas seguintes também falharam: a lista continuou fora de ordem e, depois, o roteiro clicou no lugar errado do cabeçalho |
| 4.2, Negrito | o roteiro selecionou também o marcador da lista, que o editor continua sozinho na linha nova |

**Observações**

1. **"Votos" e "Registros de perfis" não vêm em ordem de data.** Sem ordem definida, o admin usa o identificador,
   que é aleatório, e "Votos" também não tem busca. Com mais de 100 registros (aqui, 200 e 156), o mais recente
   pode ficar em outra página. Clicar no cabeçalho da data resolve: em "Registros de perfis", dois cliques trazem os
   mais novos primeiro. Isso atrapalharia quem segue o guia de incidentes, porque as seções 1.4, 2.3 e 2.4 de
   [incidentes.md](incidentes.md) mandam procurar nessas listas e não explicam como ordenar.

   **Corrigido no mesmo dia, depois da T582**: as duas listas vêm do mais recente para o mais antigo. O teste
   `test_the_most_recent_records_come_first` falhou antes da mudança. Depois dela passaram os 1485 testes do backend,
   o `ruff` (com `--no-cache`) e os 21 testes E2E que abrem o admin, e a ordem foi conferida na tela. O E2E completo
   passou na T585.
2. **Os números não foram os do roteiro.** O quickstart fala em "nº 2", mas os testes E2E já tinham usado os números
   até 56. As versões criadas foram da nº 57 em diante, e a nº 58 veio depois de excluída a nº 57, como esperado.

**Como a configuração foi mudada**: `LAB_INITIAL_MEMBERS` (cenário 3) e `AI_ENABLED` (cenários 4 e 5) foram trocadas
por um arquivo temporário de sobreposição do Compose, sem tocar no `.env`. Com a IA ligada, o `beat` ficou parado
para não reprocessar avaliações pendentes antigas.

**Estado no fim**: `lab1` ativo e no Laboratório, configuração original, IA desligada e só a versão nº 1, ativa. A
conta fictícia foi removida do Keycloak e do banco. Restam no banco as ideias "Validação 003 …" e um efeito do
cenário 3: `servidor1`, por ter saído do Laboratório, não vota nas ideias publicadas antes disso (`FORMER_LAB`).

### Ocorrências do nome antigo que restam (T581)

Busca 1, pelo nome antigo:

| Arquivo | Ocorrência | Exceção que a permite |
|---------|------------|-----------------------|
| `specs/001-catalogo-ideias-mvp/spec.md`, linhas 64, 69, 78, 92, 105, 107, 115 e 117 | "painel de emergência" | sessões datadas de Clarifications, de 2026-12-18 a 2026-12-22 |
| `docs/adr/README.md`, linha 14 | título do ADR 0006 | título do ADR 0006 no índice |
| `docs/adr/0011-admin-do-laboratorio.md`, linha 5 | "painel de emergência da TI" | referência ao ADR 0006 |
| `backend/tests/anonymity/test_admin_access.py`, linhas 78 a 80 | `EMERGENCY_ADMIN_USERS` | teste que prova que a variável não tem efeito |

Busca 2, pela palavra "painel", revista linha a linha: nenhuma chama o admin de "painel" fora das Clarifications.

| Onde | Uso |
|------|-----|
| `specs/001-catalogo-ideias-mvp/spec.md`, nas mesmas oito linhas | sessões datadas de Clarifications |
| `README.md`; o resto da spec 001, com `quickstart.md` e `contracts/api.md`; `specs/002-redesign-interface/spec.md`; `backend/apps/dashboard/api.py`; `app.routes.ts`, `navigation.ts` e os testes `app.spec.ts`, `core.spec.ts` e `dashboard.spec.ts` | Painel da Gestão e rota `/painel` |
| `seed_ideas.py`, `quickstart.md` da 001 e os testes `dashboard`, `idea-editor`, `idea-card` e `page-band` | título de ideia fictícia, como "Painel de filas" |
| Testes `access.spec.ts`, `idea-editor.spec.ts` e `privacy.spec.ts` | conferem que a palavra não aparece na tela |

## Revisão do código (T582)

| Ponto | Resultado |
|-------|-----------|
| `can_use_admin` é a única fonte de acesso ao admin, e a API não a consulta | **conforme**. Só a usam `config/admin_site.py` e as propriedades de permissão de `User` (`is_staff`, `has_perm`, `has_module_perms`), que só o admin consulta. Nenhum `api.py`, `schemas.py`, `queries.py` ou outra política a usa |
| A versão do prompt não aparece em nenhum esquema de saída | **conforme**. `AIEvaluationOut` não tem o campo, e a palavra "prompt" não aparece no OpenAPI gerado |
| O registro do admin não guarda o texto do prompt | **conforme**. `__str__` traz só o número, e a mensagem, só a ação. Nos 132 registros do prompt no banco não há nenhum dos textos salvos nesta validação; `test_every_change_is_logged_without_the_text` cobre a regra |
| Quem age sobre si mesmo não recebe erro, mesmo com a sessão apagada | **conforme**. A desativação foi feita no cenário 3; eliminar os próprios dados e liberar o próprio e-mail são cobertos por `test_erasing_oneself_ends_the_session_and_keeps_the_record` e `test_releasing_ones_own_e_mail_ends_the_session` |
| Itens de revisão da constituição: anonimato, acesso ao admin, dados enviados à IA e acessibilidade | **conforme**, detalhado abaixo |

Itens de revisão da constituição 2.0.0:

- **Anonimato (III)**: `apps/ideas/policies.py` não considera o admin. O autor aparece só para ele mesmo e para o
  Laboratório até a revelação, que permanece depois da reabertura. A suíte de anonimato passou inteira.
- **Acesso ao admin (III)**: vem só do perfil, calculado a cada pedido, sem lista na configuração. Toda alteração
  fica no registro, que é só para leitura.
- **Dados enviados à IA e anexos (V)**: `payload.py` lê só título, descrição e anexos, com nomes gerados. Do prompt vai
  só o texto, sem autor nem número. O tratamento de anexos não mudou nesta funcionalidade.
- **Acessibilidade (IV)**: axe sem erros na lista, na edição e numa versão do prompt, nos temas claro e escuro. Teclado,
  320 px, botões de 44 px e campo simples de reserva passaram no E2E.

A revisão foi feita pelo Claude Code, por leitura do código e consulta ao ambiente. Não substitui a de outra pessoa.

## Testes feitos por uma pessoa

Não foram feitos. Por decisão do responsável, em 2026-12-30, ficaram fora do escopo desta funcionalidade:

- **SC-304**: o tempo para mudar o prompt e para reativar a versão anterior.
- **SC-309**: seguir cada procedimento de [incidentes.md](incidentes.md) do começo ao fim.

Os dois critérios continuam na spec, sem medição. As funções que eles usam têm testes automáticos.
