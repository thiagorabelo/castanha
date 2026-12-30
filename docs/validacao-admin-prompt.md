# Validação do admin do Laboratório e do prompt da IA editável

Resultados da funcionalidade 003. O roteiro está no
[quickstart](../specs/003-admin-prompt-ia/quickstart.md), e as tarefas, em
[tasks.md](../specs/003-admin-prompt-ia/tasks.md), T578 a T585.

**Situação**: pendente. Nada foi validado ainda.

**Data**: pendente · **Commit**: pendente

## Suítes automáticas (T578 e T585)

| Suíte | Primeira execução (T578) | Execução final (T585) |
|-------|--------------------------|-----------------------|
| Backend (`pytest`) | pendente | pendente |
| Anonimato (`pytest tests/anonymity`) | pendente | pendente |
| `ruff check` e `ruff format --check` | pendente | pendente |
| `makemigrations --check --dry-run` | pendente | pendente |
| Vitest | pendente | pendente |
| `npm run lint` | pendente | pendente |
| `npm run format:check` | pendente | pendente |
| E2E + axe | pendente | pendente |

## Critérios de sucesso

| Critério | Medição | Resultado |
|----------|---------|-----------|
| SC-301 | `anonymity/test_admin_access.py`; cenário 1 | pendente |
| SC-302 | `tests/anonymity`, pasta inteira; cenários 1 e 2 | pendente |
| SC-303 | `integration/test_admin.py` e `test_prompt_admin.py`; cenários 2 e 4 | pendente |
| SC-304 | cenário 4, passo 8, com o tempo anotado (manual) | pendente |
| SC-305 | `integration/test_ai_evaluation.py` e `test_prompt_migration.py`; cenário 4 | pendente |
| SC-306 | `contract/test_ai_payload.py` e `unit/test_ai_client.py` | pendente |
| SC-307 | cenário 7 | pendente |
| SC-308 | `e2e/admin-prompt.spec.ts`; cenário 4 | pendente |
| SC-309 | cenário 8 (manual) | pendente |

## Cenários do quickstart

| Cenário | Tarefa | Resultado |
|---------|--------|-----------|
| 1. Acesso | T579 | pendente |
| 2. Votos | T579 | pendente |
| 3. Laboratório sem membro ativo | T579 | pendente |
| 4. Prompt, menos o passo 8 | T580 | pendente |
| 5. Edição simultânea | T580 | pendente |
| 6. Textos | T581 | pendente |
| 7. Nome antigo | T581 | pendente |

### Ocorrências do nome antigo que restam (T581)

| Arquivo | Ocorrência | Exceção que a permite |
|---------|------------|-----------------------|
| pendente | pendente | pendente |

## Revisão do código (T582)

| Ponto | Resultado |
|-------|-----------|
| `can_use_admin` é a única fonte de acesso ao admin, e a API não a consulta | pendente |
| A versão do prompt não aparece em nenhum esquema de saída | pendente |
| O registro do admin não guarda o texto do prompt | pendente |
| Quem age sobre si mesmo não recebe erro, mesmo com a sessão apagada | pendente |
| Itens de revisão da constituição: anonimato, acesso ao admin, dados enviados à IA e acessibilidade | pendente |

## Testes feitos por uma pessoa

### Tempo para mudar o prompt (T583, SC-304)

Feito por alguém do Laboratório que não participou do desenvolvimento. Limite: menos de 2 minutos cada.

| Ação | Tempo | Precisou da TI? | Data |
|------|-------|-----------------|------|
| Mudar o prompt | pendente | pendente | pendente |
| Reativar a versão anterior | pendente | pendente | pendente |

### Guia de incidentes (T584, SC-309)

Uma linha por procedimento de [incidentes.md](incidentes.md), seguido como `lab1` e com dados fictícios.

| Procedimento | Concluído sem a TI nos passos do admin? | Observações | Data |
|--------------|-----------------------------------------|-------------|------|
| pendente | pendente | pendente | pendente |
