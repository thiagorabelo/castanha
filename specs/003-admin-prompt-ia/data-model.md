# Data Model: Admin do Laboratório e Prompt da IA Editável

Só as mudanças em relação ao [modelo da 001](../001-catalogo-ideias-mvp/data-model.md). Decisões em
[research.md](./research.md).

## PromptVersion (novo, `apps/ai_evaluation`)

| Campo | Tipo | Regras |
|-------|------|--------|
| number | inteiro positivo, PK | sequencial a partir de 1; atribuído pelo serviço, nunca digitado |
| text | texto | 1 a 10.000 caracteres, sem contar espaços das pontas; quebras de linha em `\n` |
| author | FK User (`PROTECT`), opcional | vazio só na versão 1 |
| created_at | data e hora | automática |
| is_active | booleano | no máximo uma linha verdadeira (`UniqueConstraint` condicional) |

- **Imutável**: só `is_active` muda, e só pelos serviços abaixo. Sem exclusão.
- `__str__`: "Versão N do prompt". Não traz autor nem texto, porque é copiado para o registro do admin.
- O texto não pode conter dados de pessoas. O sistema lembra disso na tela, mas não verifica.
- Eliminar os dados do autor mantém a versão, ligada ao cadastro com valores neutros.

### Operações (`apps/ai_evaluation/services.py`)

Todas em transação e com a versão 1 travada primeiro (R304).

| Operação | Efeito | Registro |
|----------|--------|----------|
| Criar | desativa a ativa e cria `max + 1`, ativa, com autor | `LogEntry` de inclusão |
| Reativar | desativa a ativa e ativa a escolhida, sem copiar o texto | `LogEntry` de alteração: "Versão reativada." |
| Reativar a que já é ativa | nada muda; mensagem informativa | nenhum |

### Recusas ao criar

Conferidas nesta ordem. Nenhuma grava dados, e todas mantêm o texto digitado.

1. Vazio ou só espaços.
2. Mais de 10.000 caracteres.
3. A versão ativa mudou desde a abertura da tela (R310).
4. Texto igual ao da versão ativa.

Texto igual ao de uma versão antiga, que não é a ativa, é aceito e cria uma versão.

## AIEvaluation (alterado)

| Campo novo | Tipo | Regras |
|------------|------|--------|
| prompt_version | FK PromptVersion (`PROTECT`), opcional | gravado em cada `PENDING → RUNNING`; vazio enquanto nunca começou |

- Aparece no admin, somente leitura, na lista e no detalhe.
- **Não** entra em `AIEvaluationOut` nem em outra resposta da API.
- Os estados e as transições não mudam.

## User e RoleGrant (sem mudança de esquema)

- Acesso ao admin: calculado, `is_active and is_lab`. Substitui o cálculo por `EMERGENCY_ADMIN_USERS`.
- `is_lab` também passa a ser concedido no login de um cadastro existente, nas condições de FR-306, com
  `RoleGrant(role=LAB, action=GRANT, actor=null)`.

## Motivos de bloqueio do voto

`EMERGENCY_ADMIN` deixa de existir. Ficam, nesta ordem: `VOTING_CLOSED`, `AUTHOR`, `LAB`, `FORMER_LAB`.

## Migração

`ai_evaluation/0003`: cria a tabela, acrescenta a FK, cria a versão 1 (ativa, sem autor) e a liga às
avaliações concluídas ou já iniciadas (R305). Nenhum outro app tem migração.
