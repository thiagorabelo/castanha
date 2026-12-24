# 0009 — O cliente do Castanha segue o padrão do Keycloak do TRE-PI

- **Situação**: aceita
- **Data**: 2026-12-22
- **Substitui**: em parte a [0007](0007-login-somente-keycloak.md) (a condição de implantação
  pendente, "confirmação de que ninguém consegue alterar o próprio e-mail no realm")
- **Referências**: [ADR 0008](0008-saida-encerra-sessao-keycloak.md) (o ID token guardado para a
  saída traz, em produção, também CPF e vínculo); Princípio V da constituição (1.6.0); FR-002, FR-009, FR-100, FR-102, FR-103, FR-104,
  FR-108, FR-111; research R2

## Contexto

O Laboratório levantou, só por leitura, a configuração do Keycloak de produção (realm `TRE-PI`,
versão 24.0.4). Dois pontos afetam o Castanha:

- Os clientes web recebem os escopos padrão do realm. O escopo `profile` tem, além dos mapeadores
  padrão, `cpf` e `vinculoTre`, os dois com *Add to ID token*. Todo cliente que segue o padrão recebe
  o CPF e o vínculo com o TRE da pessoa no ID token.
- O atributo `email` pode ser editado pelo próprio usuário. O e-mail define quem entra no
  Laboratório (FR-006) e quem acessa o painel de emergência (FR-007). A ADR 0007 deixou pendente
  confirmar que ninguém altera o próprio e-mail.

O Castanha guarda o ID token na sessão, no banco, porque o envia como `id_token_hint` na saída
(ADR 0008). O Keycloak confere a assinatura desse token, então ele é guardado inteiro, com todas as
*claims*.

## Decisão

1. **O cliente `castanha` segue o padrão da equipe do Keycloak**: escopos padrão do realm,
   inclusive o `profile` com CPF e `vinculoTre`. O Castanha não pede configuração diferente e
   continua pedindo `openid email profile`.
2. **CPF, vínculo e outros dados extras do ID token são aceitos, com limites** (FR-111):
   - não são copiados para o cadastro, usados em regras, exibidos (nem no painel de emergência),
     enviados a outro serviço nem escritos em logs;
   - existem no sistema só dentro do ID token guardado na sessão;
   - a sessão é apagada ao sair, ao desativar a pessoa, ao liberar o e-mail e ao eliminar os dados
     dela; se expirar, é apagada pela limpeza diária, no máximo 1 dia depois do vencimento;
   - a página de privacidade informa o recebimento (FR-100).
3. **O e-mail editável pela pessoa é risco aceito.** Não será pedida mudança à TI. Proteções:
   - o realm proíbe e-mails repetidos;
   - o Castanha recusa e-mail que já pertence a outro usuário (FR-108);
   - cada troca de e-mail percebida no login fica registrada para a TI, só com a pessoa e a data e
     hora (FR-102).

## Impacto na proteção de dados

- **Dado novo tratado**: CPF e vínculo com o TRE, de todo usuário que entra. O CPF é dado pessoal
  comum, mas identifica a pessoa fora do tribunal, e seu vazamento facilita fraudes.
- **Finalidade**: nenhuma no Castanha. O tratamento é só armazenamento temporário, consequência de
  guardar o ID token para a saída. O Castanha não precisa desses dados, e o caso segue a exceção do
  Princípio V da constituição (1.6.0) para dados enviados por padrão pelo provedor de login.
- **Onde ficam**: na tabela de sessões do banco, por até 8 horas de sessão mais 1 dia, ou menos. Podem
  permanecer nas cópias de segurança do banco até elas expirarem, como os demais dados apagados
  (spec, Assumptions).
- **Quem pode ver**: só quem tem acesso direto ao banco (a TI). Nenhuma tela, API ou log os expõe.
  O ID token passa pelo navegador da própria pessoa no redirecionamento da saída.
- **Transparência**: a página de privacidade informa o recebimento, o uso nenhum e o prazo.
- **Alternativa que eliminaria o risco**: um cliente sem esses mapeadores. Foi descartada para não
  criar uma exceção ao padrão do realm (decisão 1).

## Consequências

- O Keycloak local passa a imitar o de produção: escopos padrão, `cpf` e `vinculoTre` no `profile`,
  e-mail editável pelo usuário, sessões e tokens com os valores de produção (research R2).
- Um teste confere o realm local contra esses valores, e o provedor OIDC falso dos testes emite as
  mesmas *claims*.
- A desativação passa a apagar as sessões da pessoa na hora, além de bloquear o pedido seguinte.
- Novo registro de auditoria: `EmailChange`.
- A condição de implantação sobre o e-mail sai da lista. Se a TI acrescentar outros dados ao
  `profile`, a regra de FR-111 já vale para eles; basta atualizar a página de privacidade.
- Uma pessoa que troque o próprio e-mail por um e-mail livre listado em `EMERGENCY_ADMIN_USERS` ganha
  acesso ao painel; se estiver em `LAB_INITIAL_MEMBERS` e for o primeiro acesso, ganha o perfil
  Laboratório. O registro da troca permite à TI perceber e reverter.

## Alternativas consideradas

- **Pedir um cliente sem CPF e `vinculoTre`**: elimina o dado, mas cria uma exceção que a equipe do
  Keycloak precisaria manter.
- **Guardar só parte do ID token**: o `id_token_hint` alterado perde a assinatura, e o Keycloak o
  recusaria.
- **Não guardar o ID token**: a saída sempre mostraria a confirmação do Keycloak, contra a ADR 0008.
- **Pedir à TI que o e-mail não seja editável**: a decisão é de quem administra o realm.
- **Conferir que o e-mail é `username@domínio`**: pode haver exceções, e pessoas legítimas seriam
  recusadas.
