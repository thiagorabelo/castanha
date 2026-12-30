# 0011 — Admin do Laboratório, com o prompt da IA editável

- **Situação**: aceita
- **Data**: 2026-12-30
- **Substitui**: a [0006](0006-painel-de-emergencia.md) (painel de emergência da TI)
- **Referências**: Princípio III da constituição (2.0.0); [spec 003](../../specs/003-admin-prompt-ia/spec.md)
  (FR-301 a FR-328); decisões R301 a R310 de
  [research.md](../../specs/003-admin-prompt-ia/research.md)

## Contexto

O Django admin em `/admin/` serve para corrigir o que as telas não permitem: retirar dados pessoais de
um texto, desativar uma conta de setor, atender a um pedido de eliminação, liberar um e-mail. Pela 0006,
só entravam pessoas da TI listadas na configuração, e por ele a TI via o autor das ideias durante a
votação.

A constituição 2.0.0 mudou a regra: só o Laboratório, que já vê o autor para fazer a curadoria, tem
acesso ao admin, e a TI deixa de ser exceção ao anonimato.

Além disso, o texto que orienta a IA (o prompt) só mudava com uma nova publicação do sistema, embora quem
saiba avaliar as sugestões seja o Laboratório.

## Decisão

**Acesso**

- Entra no admin todo usuário ativo com o perfil Laboratório, e ninguém mais. O acesso é calculado a cada
  pedido (`is_active and is_lab`), sem campo próprio no banco.
- Não há lista de autorizados na configuração. A variável que a 0006 usava para isso deixa de existir e, se
  ficar no ambiente, não tem efeito.
- **Recuperação**: enquanto o Laboratório não tiver nenhum membro ativo, quem estiver em
  `LAB_INITIAL_MEMBERS` recebe o perfil ao entrar, mesmo já cadastrado, com registro. A lista não reativa
  um cadastro desativado. Havendo membro ativo, ela só vale no primeiro acesso.
- O admin não ganha restrições novas, nem para o membro que é autor da ideia alterada. As exceções são as
  regras das versões do prompt. As regras das telas e da API não mudam por causa do admin.

**Proteções**, mantidas da 0006 e repetidas aqui para que este registro se baste:

- entrada só pelo login institucional ([0002](0002-sessao-oidc-backend.md)), sem formulário nem troca de
  senha; "Sair" leva a `/sair`, como no restante do sistema
  ([0008](0008-saida-encerra-sessao-keycloak.md));
- cada alteração fica no `LogEntry` do Django (quem, o quê, quando), também em lote, somente para leitura
  e permanente. "O quê" é o tipo e o identificador do item, a ação e os campos, nunca os valores;
- usuários sem inclusão nem exclusão, com nome, e-mail, login e identificador da conta não editáveis;
- perfil só para pessoa ativa, com registro de cada mudança, e sem retirada do último membro ativo do
  Laboratório;
- "Eliminar dados pessoais" e "Liberar e-mail" com página de confirmação e avisos;
- histórico de perfis e trocas de e-mail somente para leitura; recusas de acesso só podem ser excluídas;
- nas mudanças de status e nas ações de moderação, só a justificativa é editável;
- ideias publicadas e comentários sem exclusão;
- avaliações da IA sem inclusão, só com a situação, as notas e as sugestões editáveis;
- notificações sem inclusão, só com o assunto e o texto editáveis;
- anexos sem inclusão nem alteração: só podem ser vistos e excluídos;
- média e contagem recalculadas a cada mudança nos votos;
- dados da prova de login nunca exibidos.

A faixa de aviso fixa sai. As orientações dela estão em [docs/incidentes.md](../incidentes.md).

**Prompt da IA**

- A parte editável fica no banco, em versões numeradas e imutáveis (`PromptVersion`), com autor e data.
  Exatamente uma está ativa e vale para as avaliações que começarem depois. Uma versão antiga pode ser
  reativada, e pode ser excluída se não for a ativa nem a nº 1.
- A parte fixa fica no código e é enviada sempre, depois da editável. Ela manda ignorar instruções
  contidas nas ideias e responder no formato pedido.
- Cada avaliação registra a versão usada, visível só no admin.
- O campo de edição usa o EasyMDE 2.21.0 e os ícones do Font Awesome Free 7.3.1, guardados no repositório e
  servidos pela aplicação. Nenhum pedido sai para outro endereço, e sem o script o campo simples funciona.

## Consequências

- A TI sem o perfil Laboratório vota como qualquer servidor e não vê o autor. Ela continua responsável pela
  infraestrutura, pela configuração e pelos registros técnicos.
- Um membro do Laboratório pode alterar votos no admin, inclusive os da própria ideia, com registro.
- Sem membro ativo, ninguém entra no admin até o login de alguém de `LAB_INITIAL_MEMBERS`.
- Nesse intervalo, quem trocar o próprio e-mail no Keycloak por um da lista poderia receber o perfil. O
  risco já era aceito no primeiro acesso ([0009](0009-padrao-keycloak-tre-pi.md)) e agora tem este novo
  alcance. A TI mantém a lista só com e-mails em uso.
- Excluir uma versão do prompt apaga a referência a ela nas avaliações que a usaram.
- Um prompt ruim pode piorar as avaliações ou fazê-las falhar, mas não impede cadastrar nem publicar
  ideias.
- Atualizar o EasyMDE e o Font Awesome é manual, por quem mantém o projeto. O passo a passo está no
  [README](../../README.md).

## Alternativas consideradas

- **Lista de autorizados na configuração**, como na 0006: contraria a constituição 2.0.0 e depende da TI a
  cada mudança.
- **`is_staff` no banco**: seria um segundo controle de acesso, que poderia divergir do perfil.
- **Papel no Keycloak**: dependeria da administração do realm.
- **Telas novas no Angular**: muito mais código para um uso raro, que o Django admin já atende.
