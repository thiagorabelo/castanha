# Data Model: Admin do Laboratório e Prompt da IA Editável

Só as mudanças em relação ao [modelo da 001](../001-catalogo-ideias-mvp/data-model.md). Decisões em
[research.md](./research.md).

## PromptVersion (novo, `apps/ai_evaluation`)

| Campo | Tipo | Regras |
|-------|------|--------|
| number | inteiro, PK automática (`BigAutoField`) | crescente a partir de 1; atribuído pelo banco, nunca digitado nem reutilizado; pode haver saltos |
| text | texto | 1 a 10.000 caracteres, sem contar espaços das pontas; quebras de linha em `\n` |
| author | FK User (`PROTECT`), opcional | vazio só na versão 1 |
| created_at | data e hora | automática |
| is_active | booleano | no máximo uma linha verdadeira (`UniqueConstraint` condicional) |

- **Onde cada regra vale**: o serviço de criação normaliza o texto, confere vazio e limite e exige o autor;
  o formulário usa a mesma função para as regras do texto. O banco garante no máximo uma versão ativa.
- **Imutável**: só `is_active` muda, e só pelos serviços abaixo.
- **Exclusão** (FR-328): permitida, uma por vez, salvo a ativa e a nº 1. A nº 1 é a trava das mudanças
  (R304) e o texto original do sistema, sem dados de pessoas.
- `__str__`: "Versão N do prompt". Não traz autor nem texto, porque é copiado para o registro do admin.
- O texto não pode conter dados de pessoas. O sistema lembra disso na tela, mas não verifica.
- Eliminar os dados do autor mantém a versão, ligada ao cadastro com valores neutros.

### Operações (`apps/ai_evaluation/services.py`)

Todas em transação e com a versão 1 travada primeiro (R304).

| Operação | Efeito | Registro |
|----------|--------|----------|
| Criar | desativa a ativa e cria outra, ativa, com autor e número novo | `LogEntry` de inclusão |
| Reativar | desativa a ativa e ativa a escolhida, sem copiar o texto | `LogEntry` de alteração: "Versão reativada." |
| Reativar a que já é ativa | nada muda; mensagem informativa | nenhum |
| Excluir | confere sob a trava que não é a ativa nem a nº 1 e apaga a linha; as avaliações ligadas ficam sem versão | `LogEntry` de exclusão, com o número e sem o texto |

### Recusas ao criar

Conferidas nesta ordem. Nenhuma grava dados, e todas mantêm o texto digitado.

1. Vazio ou só espaços.
2. Mais de 10.000 caracteres, contados depois de retirar os espaços das pontas.
3. A versão ativa mudou desde a abertura da tela (R310).
4. Texto igual ao da versão ativa.

Texto igual ao de uma versão antiga, que não é a ativa, é aceito e cria uma versão.

## AIEvaluation (alterado)

| Campo novo | Tipo | Regras |
|------------|------|--------|
| prompt_version | FK PromptVersion (`SET_NULL`), opcional | gravado em cada `PENDING → RUNNING`; vazio enquanto nunca começou ou se a versão foi excluída |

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
avaliações em `DONE`, `RUNNING` ou `FAILED`, pela situação e não por `started_at`. As em `PENDING` ficam
vazias até começar (R305). Nenhum outro app tem migração.
