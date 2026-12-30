# Feature Specification: Admin do Laboratório e Prompt da IA Editável

**Feature Branch**: `003-admin-prompt-ia`

**Created**: 2026-12-29

**Status**: Draft

**Input**: User description: "Admin do Laboratório e prompt da IA editável. O /admin/ passa a ser do Laboratório, para edições que as telas não permitem, sem lista de autorizados na configuração. O nome 'painel de emergência' deixa de existir. O Laboratório edita o prompt da IA no admin, com versões, reativação e uma parte fixa não editável. Cada avaliação registra a versão do prompt usada. A documentação vigente é atualizada e um ADR novo substitui o 0006."

## Contexto

Hoje, só pessoas da TI listadas na configuração entram em `/admin/`, chamado de "painel de
emergência". A constituição 2.0.0 (Princípio III) mudou essa regra: o acesso vem do perfil
Laboratório, e a TI deixa de ser exceção ao anonimato do autor.

Além disso, o texto que orienta a IA (o prompt) só muda com uma nova publicação do sistema. Quem
sabe avaliar a qualidade das sugestões é o Laboratório, que passa a poder ajustá-lo.

Os requisitos desta spec começam em FR-301 e SC-301. Eles alteram regras da
[spec 001](../001-catalogo-ideias-mvp/spec.md) e textos da
[spec 002](../002-redesign-interface/spec.md); em caso de conflito com elas, vale esta spec.

## Clarifications

### Session 2026-12-29

- Q: Como recuperar o acesso ao admin se o Laboratório ficar sem nenhum membro ativo? → A: A lista
  `LAB_INITIAL_MEMBERS` volta a valer enquanto não houver membro ativo. O primeiro membro será
  especial e nunca será desativado; o e-mail dele será definido depois.
- Q: O que um membro do Laboratório pode fazer com os votos das pessoas no admin? → A: Tudo o que o
  admin já permite (ver, criar, alterar e apagar), inclusive nas ideias de que é autor. O admin é uma
  ferramenta de gerência de baixo nível, para correções e ajustes, sem restrições novas. As regras
  normais continuam valendo na aplicação.
- Q: A tela de acesso recusado deve mostrar um contato do Laboratório? → A: Não. Ela só orienta a
  procurar o "Laboratório de Inovação Cajuína LAB", com esse nome.
- Q: Uma nova versão do prompt deve pedir o motivo da mudança ou avisar os outros membros? → A: Não.
  Basta o registro de quem mudou e quando.
- Q: Cada avaliação deve registrar também qual parte fixa do prompt foi usada? → A: Não. Se for
  preciso saber, a TI compara a data da avaliação com o histórico do código.

### Session 2026-12-30

Decisões tomadas na revisão do [checklist de segurança](./checklists/security.md).

- Q: O Castanha já é usado em produção, com pessoas reais? → A: Ainda não. Por isso, ninguém da TI viu
  autores reais, não há votantes a avisar e não há publicação a desfazer. (CHK302, CHK303, CHK308 e
  CHK331.)
- Q: O que fazer se um prompt salvo contiver dados de pessoas? → A: O Laboratório pode excluir a versão
  no próprio admin. Manter o histórico de prompts é desejável, mas não imprescindível. (CHK301.)
- Q: A página de privacidade deve citar o acesso técnico da TI ao banco, aos arquivos e às cópias de
  segurança? → A: Não. (CHK321.)

Decisão tomada na análise de consistência entre spec, plano e tarefas.

- Q: As escalas dos critérios ("5 = muito barato") devem ir para a parte fixa, já que a tela mostra o
  sentido delas fixo? → A: Não. Ficam na parte editável, e o risco de o prompt e a tela divergirem é
  aceito.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - O Laboratório usa o admin (Priority: P1)

Um membro do Laboratório precisa corrigir algo que as telas não permitem, como retirar um dado
pessoal do texto de uma ideia ou desativar uma conta de setor. Ele entra no admin com a sua conta
institucional e faz a correção, sem depender da TI. A alteração fica registrada.

**Why this priority**: põe o sistema de acordo com a constituição. Enquanto não for feita, a TI ainda
vê o autor durante a votação.

**Independent Test**: entrar em `/admin/` com um membro do Laboratório e com pessoas de outros
perfis; só o primeiro consegue, e a alteração que ele fizer aparece no registro.

**Acceptance Scenarios**:

1. **Given** um usuário ativo com perfil Laboratório, **When** ele abre `/admin/`, **Then** entra sem
   nenhuma configuração adicional.
2. **Given** um usuário sem o perfil Laboratório (servidor, Gestão ou TI), **When** ele abre
   `/admin/`, **Then** o acesso é negado.
3. **Given** uma pessoa sem sessão aberta, **When** ela abre `/admin/`, **Then** é levada ao login
   institucional, sem formulário de senha do admin.
4. **Given** um membro do Laboratório com o admin aberto, **When** ele perde o perfil ou é
   desativado, **Then** o pedido seguinte ao admin é negado.
5. **Given** um membro do Laboratório no admin, **When** ele altera um dado, **Then** o registro
   mostra quem alterou, o quê (o item e os campos, sem os valores) e quando, e não pode ser editado nem
   apagado.
6. **Given** um membro do Laboratório no admin, **When** ele consulta os votos de uma ideia,
   **Then** vê a nota de cada pessoa; na página da mesma ideia, vê só a média e a contagem.
7. **Given** um Laboratório sem nenhum membro ativo, **When** uma pessoa já cadastrada, ativa e
   listada em `LAB_INITIAL_MEMBERS` entra no sistema, **Then** recebe o perfil Laboratório, com
   registro, e consegue abrir o admin.
8. **Given** um membro do Laboratório que é autor de uma ideia, **When** ele corrige ou apaga um voto
   dela no admin, **Then** a alteração é aceita, a média e a contagem são atualizadas e o registro
   mostra quem a fez.
9. **Given** um Laboratório com algum membro ativo, **When** uma pessoa já cadastrada e listada em
   `LAB_INITIAL_MEMBERS`, mas sem o perfil, entra no sistema, **Then** não o recebe.
10. **Given** uma pessoa da TI sem o perfil Laboratório, **When** ela abre uma ideia de outra pessoa
   em votação, **Then** pode votar como qualquer servidor e não vê o autor.

---

### User Story 2 - O Laboratório ajusta o prompt da IA (Priority: P2)

O Laboratório percebe que as sugestões da IA estão genéricas. Um membro abre o prompt no admin,
muda o texto vendo a formatação enquanto escreve e salva. A mudança vira uma nova versão e vale para
as próximas avaliações. Se o resultado piorar, ele reativa a versão anterior.

**Why this priority**: é a capacidade nova. Dá autonomia ao Laboratório, mas depende do acesso da
User Story 1.

**Independent Test**: salvar um prompt novo, pedir uma avaliação e conferir a versão registrada nela;
reativar a versão anterior e repetir.

**Acceptance Scenarios**:

1. **Given** o sistema recém-atualizado, **When** o Laboratório abre o prompt, **Then** encontra o
   texto usado até então como versão inicial e ativa.
2. **Given** a edição do prompt, **When** o membro escreve um título, uma lista ou um negrito em
   Markdown, **Then** o campo mostra a formatação visualmente.
3. **Given** um texto alterado, **When** o membro salva, **Then** surge uma nova versão ativa, com
   autor e data, e as anteriores continuam iguais.
4. **Given** uma nova versão ativa, **When** uma avaliação começa, **Then** ela usa essa versão, sem
   nova publicação nem reinício do sistema.
5. **Given** uma versão anterior, **When** o membro a reativa, **Then** as próximas avaliações a usam,
   e fica registrado quem reativou e quando.
6. **Given** a tela do prompt, **When** o membro a consulta, **Then** vê também a parte fixa,
   identificada como não editável.
7. **Given** uma avaliação concluída, **When** o Laboratório a abre no admin, **Then** vê a versão do
   prompt usada.
8. **Given** um prompt que manda obedecer aos textos das ideias, **When** uma avaliação é feita,
   **Then** a parte fixa continua sendo enviada à IA, sem alteração.
9. **Given** uma versão que não está ativa e não é a inicial, **When** o membro a exclui e confirma,
   **Then** o texto deixa de existir no sistema, a exclusão fica registrada sem o texto e as avaliações
   que a usaram continuam iguais, sem indicar versão.
10. **Given** a versão ativa ou a inicial, **When** o membro tenta excluí-la, **Then** a exclusão não é
    aceita.

---

### User Story 3 - As pessoas recebem a orientação certa (Priority: P3)

Quem tem a entrada recusada sabe a quem recorrer: ao Laboratório, para liberar o e-mail ou reativar o
cadastro; à TI, se o login falhar. Quem lê a página de privacidade sabe quem vê os seus dados.

**Why this priority**: sem isso, as pessoas procurariam a TI, que não consegue mais resolver, e a
página de privacidade estaria errada. São textos, que dependem da User Story 1.

**Independent Test**: provocar cada tipo de recusa e ler a orientação; ler a página de privacidade e
procurar menções ao admin nas demais telas.

**Acceptance Scenarios**:

1. **Given** uma pessoa cujo e-mail já pertence a outro cadastro, **When** a entrada é recusada,
   **Then** a tela orienta a procurar o Laboratório de Inovação Cajuína LAB para liberar o e-mail.
2. **Given** uma pessoa com o cadastro desativado, **When** a entrada é recusada, **Then** a tela
   orienta a procurar o Laboratório de Inovação Cajuína LAB para reativá-lo.
3. **Given** uma falha técnica no login, **When** a tela de erro aparece, **Then** ela orienta a
   tentar de novo ou procurar a TI.
4. **Given** a página de privacidade, **When** alguém a lê, **Then** encontra que o Laboratório pode
   ver o autor durante a votação e, no admin, ver e corrigir as notas individuais, e nenhuma menção
   a esse acesso pela TI.
5. **Given** qualquer outra tela pública, **When** alguém a lê, **Then** não encontra menção ao admin.

---

### User Story 4 - A documentação descreve o sistema atual (Priority: P4)

Quem mantém, opera ou audita o Castanha encontra uma descrição única e correta de quem usa o admin,
como tratar incidentes e como testar um prompt novo.

**Why this priority**: não muda o comportamento, mas sem ela os procedimentos de incidente mandariam
a TI usar um acesso que não tem mais.

**Independent Test**: seguir os procedimentos de incidente e o roteiro de validação como membro do
Laboratório, do começo ao fim.

**Acceptance Scenarios**:

1. **Given** o guia de incidentes, **When** um membro do Laboratório o segue, **Then** consegue
   executar cada passo do admin, e os passos de infraestrutura estão atribuídos à TI.
2. **Given** o roteiro de validação, **When** alguém testa um prompt novo, **Then** encontra os passos
   para testá-lo fora da produção, registrar o resultado e copiá-lo para a produção.
3. **Given** a lista de decisões de arquitetura, **When** alguém lê a do admin, **Then** encontra a
   decisão nova, que indica substituir a 0006.

### Edge Cases

- **Laboratório sem nenhum membro ativo**: ninguém entra no admin até que uma pessoa de
  `LAB_INITIAL_MEMBERS` entre no sistema e receba o perfil (FR-306). Se o cadastro dela estiver
  desativado, ou se a lista estiver vazia, a TI põe nela o e-mail de outra pessoa. O sistema não avisa
  que o Laboratório ficou vazio: quem percebe é quem precisa do admin ou da curadoria e procura a TI.
  Quem já está com a sessão aberta precisa sair e entrar de novo para receber o perfil.
- **Último membro ativo desativa a si mesmo, elimina os próprios dados ou libera o próprio e-mail**:
  continua permitido, com o aviso que já existe nas ações de eliminar dados e liberar e-mail. Retirar o
  perfil do último membro ativo continua recusado (FR-005 da spec 001).
- **Membro do Laboratório age sobre si mesmo no admin**: ao se desativar, eliminar os próprios dados ou
  liberar o próprio e-mail, a ação termina sem erro, a sessão dele é encerrada e o pedido seguinte leva
  ao login, que recusa a entrada. Ao retirar o próprio perfil, o pedido seguinte ao admin é negado, mas
  a sessão continua no Castanha. Em todos os casos, o registro mostra a ação ligada ao cadastro dele; se
  os dados foram eliminados, com os valores neutros.
- **Formulário do admin aberto quando a pessoa perde o perfil ou é desativada**: o envio é o pedido
  seguinte; é negado e nada é salvo. O texto digitado pode se perder.
- **Pessoa com perfil Laboratório e Gestão**: entra no admin, pelo perfil Laboratório.
- **Membro do Laboratório que é autor de uma ideia**: no admin, pode ver e alterar tudo dela, como em
  qualquer outra, inclusive os votos. Nas telas e na API, segue as regras normais do autor.
- **Pessoa da TI que também é do Laboratório**: tem o acesso e as restrições do Laboratório,
  inclusive a de não votar.
- **Pessoa que estava na lista antiga**: perde o acesso ao admin na atualização. Uma lista esquecida na
  configuração não tem efeito nem impede o sistema de subir.
- **Prompt alterado com avaliações na fila ou em andamento**: as que já começaram terminam com a
  versão com que começaram; as que ainda não começaram usam a nova.
- **Avaliação refeita após falha**: usa a versão ativa no momento da nova tentativa e registra essa.
- **Prompt vazio, só com espaços ou longo demais**: não é salvo; a mensagem explica o motivo e o texto
  digitado é mantido.
- **Salvar sem mudar o texto**: nenhuma versão nova é criada.
- **Dois membros editam ao mesmo tempo**: quem salva por último é avisado de que a versão ativa mudou
  e não a substitui sem saber. O texto digitado é mantido. Uma reativação durante a edição tem o mesmo
  efeito. Se a versão ativa mudar de novo entre o aviso e o segundo salvamento, o aviso reaparece.
- **Duas reativações ao mesmo tempo**: são aplicadas uma depois da outra; vale a última, e as duas ficam
  registradas. Reativar a que já está ativa não muda nada.
- **Editor visual não carrega, no todo ou em parte**: o texto continua podendo ser lido, alterado e
  salvo (FR-314).
- **Dados de pessoas num prompt salvo**: o Laboratório ativa outra versão, o que interrompe o envio nas
  próximas avaliações, e exclui a versão com os dados (FR-328). Depois, segue o procedimento de dados
  pessoais enviados à IA (FR-106 da spec 001).
- **Prompt ruim em produção**: as avaliações podem falhar ou piorar, mas o cadastro e a publicação de
  ideias continuam funcionando (FR-327). O Laboratório reativa a versão anterior.
- **Autor de uma versão tem os dados eliminados**: a versão permanece, ligada ao cadastro com valores
  neutros.

## Requirements *(mandatory)*

### Functional Requirements

#### Acesso ao admin

- **FR-301**: O admin DEVE ser usado só para edições que as telas não permitem. DEVE ter acesso a ele
  todo usuário ativo com perfil Laboratório, autenticado com a conta institucional, e ninguém mais.
  O acesso DEVE ser verificado a cada pedido: quem perde o perfil tem negado o primeiro pedido feito
  depois da mudança, e quem é desativado é levado ao login, que recusa a entrada. Isso vale também para o
  envio de um formulário já aberto, que NÃO DEVE salvar nada.
- **FR-302**: NÃO DEVE existir lista de pessoas autorizadas ao admin na configuração. A configuração
  `EMERGENCY_ADMIN_USERS` deixa de existir. `LAB_INITIAL_MEMBERS` não é uma lista dessas: ela só concede
  o perfil Laboratório (FR-006 da spec 001 e FR-306), e estar nela sem ter o perfil não dá acesso.
- **FR-303**: O admin DEVE permitir ao Laboratório ver, criar, alterar e apagar votos, com as notas
  individuais, e atualizar a média e a contagem da ideia. Nas telas e na API, as notas individuais
  DEVEM continuar ocultas para todos, inclusive para o Laboratório.
- **FR-326**: O admin NÃO DEVE ganhar restrições novas, além das regras das versões do prompt (FR-315,
  FR-319, FR-321 e FR-328), nem mesmo para o membro que é autor da ideia alterada. As proteções atuais,
  de FR-305, continuam. As regras das telas e da API NÃO DEVEM mudar por causa do acesso ao admin.
- **FR-304**: Nas telas e na API, membros do Laboratório DEVEM continuar sem votar, nas regras atuais
  (FR-036 da spec 001). O bloqueio de voto por acesso ao painel (FR-037 da spec 001) deixa de existir, com o seu
  motivo e a sua mensagem.
- **FR-305**: O registro de cada alteração (quem, o quê, quando) e as demais proteções atuais do admin
  DEVEM continuar. "O quê" é o tipo e o identificador do item, a ação e os campos alterados, sem os
  valores anteriores nem os novos. A regra é a mesma quando o membro age sobre a própria ideia ou o
  próprio cadastro. As proteções são:
  - registro somente para leitura e permanente;
  - entrada só pelo login institucional, sem formulário nem troca de senha, e saída igual à do restante
    do sistema;
  - usuários sem inclusão nem exclusão, com nome, e-mail, login e identificador da conta não editáveis;
  - perfil só para pessoa ativa, com registro de cada mudança, e sem retirada do último membro ativo do
    Laboratório;
  - ações de eliminar dados pessoais e liberar e-mail com confirmação e avisos;
  - histórico de perfis e trocas de e-mail somente para leitura; recusas de acesso só podem ser
    excluídas;
  - nas mudanças de status e nas ações de moderação, só a justificativa é editável;
  - ideias publicadas e comentários sem exclusão;
  - avaliações da IA sem inclusão, só com a situação, as notas e as sugestões editáveis;
  - e-mails (notificações) sem inclusão, só com o assunto e o texto editáveis;
  - anexos sem inclusão nem alteração: só podem ser vistos e excluídos;
  - média e contagem recalculadas a cada mudança nos votos;
  - dados da prova de login nunca exibidos.
- **FR-306**: Enquanto o Laboratório não tiver nenhum membro ativo, uma pessoa cujo e-mail esteja em
  `LAB_INITIAL_MEMBERS` DEVE receber o perfil Laboratório ao entrar, mesmo que já tenha cadastro. Se
  várias entrarem ao mesmo tempo, ao menos uma DEVE recebê-lo e nenhuma DEVE ver erro. O normal é só uma
  receber; é aceito que duas recebam em casos raros, todas com registro. A
  concessão DEVE ser registrada, sem responsável, como a do primeiro acesso. Havendo membro ativo, a
  lista DEVE continuar valendo só no primeiro acesso (FR-006 da spec 001). Ela NÃO DEVE reativar um
  cadastro desativado.
- **FR-307**: As tarefas que a TI fazia no painel (desativar e reativar cadastros, liberar e-mail,
  eliminar dados pessoais, consultar recusas de acesso e trocas de e-mail) DEVEM passar ao
  Laboratório. A TI continua responsável pela infraestrutura, pela configuração e pelos registros
  técnicos. Quando um desses procedimentos exigir retirar um e-mail de `LAB_INITIAL_MEMBERS`, o
  Laboratório DEVE pedir isso à TI antes de executá-lo.

#### Nome e textos

- **FR-308**: O nome "painel de emergência" DEVE ser substituído por "admin" no código, nas telas e na
  documentação vigente.
- **FR-309**: A faixa de aviso fixa do admin DEVE ser retirada. As orientações que ela traz DEVEM estar
  no guia de incidentes.
- **FR-310**: As telas fora do admin NÃO DEVEM mencioná-lo, com exceção da página de privacidade.
- **FR-311**: A página de privacidade DEVE informar, de forma breve, que o Laboratório usa o admin e
  nele pode ver e corrigir os votos, com as notas individuais. Ela DEVE indicar o Laboratório, e não
  a TI, em tudo o que passou a ele (FR-307): desativar acessos, liberar e-mails, eliminar dados pessoais
  e consultar recusas de acesso e trocas de e-mail. DEVE informar também que fica registrado quem criou,
  reativou ou excluiu uma versão do prompt da IA, para prestação de contas, visível só ao Laboratório e
  pelo mesmo prazo dos demais registros de decisões. A página trata do acesso pelo sistema e não cita o
  acesso técnico da TI à infraestrutura.
- **FR-312**: As telas de acesso recusado DEVEM orientar a procurar o "Laboratório de Inovação Cajuína
  LAB", com esse nome e sem e-mail nem telefone, quando o e-mail já pertence a outro cadastro e quando
  o cadastro está desativado. Nas falhas técnicas do login, DEVEM
  continuar orientando a tentar de novo ou procurar a TI.

#### Prompt da IA

- **FR-313**: O Laboratório DEVE poder editar o prompt da IA no admin, num campo que mostre visualmente
  a formatação Markdown durante a escrita.
- **FR-314**: O campo e a sua barra de formatação DEVEM:
  - funcionar sem pedir nada a outro endereço, mesmo que o texto tenha imagens ou links externos;
  - poder ser usados só com o teclado, inclusive para sair do campo;
  - ter nome para leitor de tela no campo, na barra e em cada botão;
  - ter contraste suficiente nos temas claro e escuro;
  - caber numa tela de 320 px de largura, sem rolagem lateral no campo nem na barra, com botões de ao
    menos 44 px;
  - permitir ler, alterar e salvar o texto se o script, o estilo ou os ícones não carregarem. Sem o
    script, aparece o campo simples; sem o estilo ou os ícones, os botões mantêm o nome e a função.

  Os controles padrão do admin, iguais aos das outras telas dele, ficam fora desta exigência.
- **FR-315**: Cada mudança salva DEVE criar uma versão numerada, com autor e data. O texto de uma versão
  NÃO DEVE ser alterado; ela só pode ser excluída nas condições de FR-328. Exatamente uma versão DEVE
  estar ativa. O sistema NÃO DEVE pedir o motivo da mudança nem avisar os outros membros.
- **FR-328**: O Laboratório DEVE poder excluir uma versão no admin, com confirmação, salvo a ativa e a
  inicial. A exclusão DEVE apagar o texto e ficar registrada (quem, qual número e quando), sem o texto. O
  número NÃO DEVE ser reutilizado. As avaliações que usaram a versão DEVEM continuar iguais, sem indicar
  versão.
- **FR-316**: O texto editável em uso na data da atualização DEVE ser a versão inicial, sem autor.
- **FR-317**: O Laboratório DEVE poder ver todas as versões e reativar uma anterior. A reativação DEVE
  registrar quem a fez e quando, sem criar uma cópia do texto.
- **FR-318**: A versão ativa DEVE valer para toda avaliação que começar depois da mudança, sem nova
  publicação nem reinício do sistema.
- **FR-319**: Cada avaliação DEVE registrar, ao começar, a versão do prompt usada, visível ao
  Laboratório no admin. As avaliações anteriores a esta funcionalidade que já tinham começado
  (concluídas, em andamento ou com falha) DEVEM indicar a versão inicial; as que nunca começaram ficam
  sem versão até começar, e as que esperam uma nova tentativa na data da atualização, até recomeçar. O
  registro cobre só a parte editável, não a parte fixa (FR-320).
- **FR-320**: Uma parte do prompt DEVE ser fixa e enviada em toda avaliação, qualquer que seja a versão
  ativa. Ela manda ignorar instruções contidas no título, na descrição e nos anexos das ideias e
  responder no formato pedido. A tela do prompt DEVE mostrá-la, identificada como não editável. O sistema
  garante o envio dela, não que a IA obedeça. A proteção contra uma resposta indevida é a validação do
  formato e o fato de a IA só orientar (Princípio II).
- **FR-321**: O sistema NÃO DEVE salvar um prompt vazio ou com mais de 10.000 caracteres, nem criar
  versão quando o texto é igual ao da ativa. Antes de contar, comparar e salvar, DEVE retirar os espaços
  e as linhas em branco das pontas e contar cada quebra de linha como um caractere. DEVE avisar quando a
  versão ativa tiver mudado durante a edição, por um texto novo ou por uma reativação, sem substituí-la.
  O aviso DEVE se repetir a cada nova mudança. Em toda recusa, o texto digitado DEVE ser mantido.
- **FR-322**: A tela do prompt DEVE lembrar que o texto é enviado ao serviço de IA, não pode conter
  dados de pessoas e deve ser testado fora da produção antes de ser usado.
- **FR-323**: O roteiro do quickstart DEVE incluir o teste de um prompt novo fora da produção, com
  ideias fictícias, o registro do resultado e a cópia manual do texto aprovado para a produção. O teste
  exige um ambiente fornecido pela TI e ligado à IA do TRE, no qual quem testa tenha o perfil
  Laboratório. O resultado é guardado pelo Laboratório, com os seus documentos, fora do Castanha.
- **FR-327**: Um prompt que cause falhas ou respostas ruins NÃO DEVE impedir salvar nem publicar ideias.
  O autor DEVE ver o que já vê hoje: a informação de que a avaliação falhou, que isso não afeta a ideia e
  a opção de tentar de novo. O Laboratório percebe o problema na lista de avaliações do admin, que DEVE
  mostrar a situação e a versão do prompt de cada uma. O sistema NÃO avisa sozinho nem troca a versão.

#### Documentação

- **FR-324**: DEVEM ser atualizados: spec, contratos, modelo de dados e quickstart da 001; spec da 002;
  README; CLAUDE.md; `.env.example`; e `docs/incidentes.md`. Na spec da 001, mudam:
  - **acesso, nome ou responsável**: FR-001, FR-005 a FR-007, FR-009, FR-060, FR-089, FR-100, FR-102,
    FR-103, FR-107, FR-108, FR-110 e FR-111;
  - **votos**: FR-030, FR-035 e FR-037 (que sai). FR-036 não muda;
  - **incidentes**: FR-106, que ganha o caso de dados de pessoas no prompt;
  - fora dos requisitos: a tabela do ciclo de vida, os casos de borda, a justificativa dos campos, a
    entidade "Alteração no painel de emergência" e as premissas que citam o painel ou a TI.
- **FR-325**: Um ADR novo DEVE substituir o 0006. No 0006, só a situação muda, para apontar o
  substituto. Tarefas concluídas e o conteúdo dos ADRs antigos NÃO DEVEM ser reescritos.

### Justificativa dos campos e passos (Princípio IV)

Só o Laboratório usa a tela do prompt. Nada muda para quem cadastra ou avalia ideias.

- **Texto do prompt**: é o que se quer mudar, e o único campo a preencher. Já vem com o texto ativo.
- **Lembretes e parte fixa**: só leitura, sem exigir clique. Evitam enviar dados de pessoas e repetir o
  que já é enviado.
- **Segundo salvamento, só quando a versão ativa mudou**: evita apagar sem saber o trabalho de outro.
- **Escolher a versão a reativar**: indica qual texto volta a valer. Não pede confirmação, porque pode
  ser desfeito.
- **Confirmação ao excluir uma versão**: a exclusão não tem volta.

### Key Entities

- **Versão do prompt**: um texto editável do prompt. Atributos: número, texto, autor (vazio na versão
  inicial), data de criação e se é a ativa. Não muda depois de criada, salvo a indicação de ativa. Pode
  ser excluída nas condições de FR-328.
- **Parte fixa do prompt**: instruções de segurança e de formato, definidas pelo sistema e iguais para
  todas as versões.
- **Avaliação da IA** (existente): passa a indicar a versão do prompt usada, enquanto ela existir.
- **Alteração no admin** (existente): registro de cada alteração, agora feita pelo Laboratório. Inclui a
  criação, a reativação e a exclusão de versões do prompt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-301**: 100% dos usuários ativos do Laboratório entram no admin, e 100% das tentativas dos demais
  perfis são negadas.
- **SC-302**: Fora do admin, em 100% das telas e respostas da API, ninguém além do próprio autor e do
  Laboratório recebe a identidade do autor enquanto ele não for revelado, e ninguém recebe a nota
  individual de outra pessoa, em nenhum momento.
- **SC-303**: 100% das alterações feitas no admin, inclusive no prompt, aparecem no registro com quem, o
  quê e quando.
- **SC-304**: Um membro do Laboratório muda o prompt, ou volta à versão anterior, em menos de 2 minutos
  e sem ajuda da TI.
- **SC-305**: 100% das avaliações iniciadas depois de uma mudança usam a nova versão, e 100% das
  avaliações que o sistema conclui indicam a versão usada. Ficam fora da conta as que alguém marcou como
  concluídas à mão no admin e as que usaram uma versão excluída depois.
- **SC-306**: Com qualquer versão ativa, 100% dos envios à IA contêm a parte fixa completa.
- **SC-307**: Uma busca por "painel de emergência" não encontra nada no código, nas telas nem na
  documentação vigente. Não contam o histórico (Assumptions), o título do ADR 0006, a referência a ele no
  ADR que o substitui e o teste que prova que a configuração antiga não tem efeito.
- **SC-308**: O uso da tela do prompt não gera nenhum pedido a endereço de fora do sistema, inclusive com
  um texto que tenha imagens e links externos.
- **SC-309**: Um membro do Laboratório executa sem a TI todos os passos feitos no admin que o guia de
  incidentes descreve. Os passos de configuração e infraestrutura, como retirar um e-mail de
  `LAB_INITIAL_MEMBERS`, são da TI e estão identificados assim no guia.

## Assumptions

- **Ainda sem produção**: o Castanha não tem usuários reais, e esta funcionalidade entra antes do
  primeiro uso em produção. Por isso, quem usava o painel pela lista antiga pode votar normalmente, não
  há votantes a avisar sobre FR-303 (basta a página de privacidade) e não se define a volta a uma versão
  anterior do sistema. Se a produção começar antes, esses três pontos DEVEM ser revistos.
- **Editor**: é o EasyMDE 2.21.0, com uma barra de 8 botões e ícones do Font Awesome Free 7.3.1 (estilo
  "solid"), tudo guardado no projeto e servido pelo próprio sistema. A justificativa está no plano.
- **Condição para a implantação**: em produção, os arquivos do admin e do editor DEVEM ser entregues pelo
  sistema. Sem eles, o campo simples funciona, mas FR-313 não é atendido. A forma é definida no deploy.
- **Falhas de segurança do editor e dos ícones**: quem mantém o projeto confere os avisos do EasyMDE, do
  CodeMirror que ele inclui e do Font Awesome antes de cada publicação do sistema e atualiza os arquivos
  se houver falha que afete o uso feito aqui.
- **E-mail alterável no Keycloak**: uma pessoa poderia trocar o próprio e-mail por um de
  `LAB_INITIAL_MEMBERS` ainda sem dono e receber o perfil Laboratório, no primeiro acesso ou quando não
  houver membro ativo. Com ele, ela usaria o admin e veria autores e notas. O risco, já aceito na spec
  001, continua aceito com esse alcance. Permanecem o registro da troca de e-mail e o da concessão, e a
  TI deve manter a lista só com e-mails em uso.
- **Divisão do prompt**: a parte editável começa com o papel da IA, os três critérios com as suas
  escalas e o pedido de sugestões. A parte fixa começa com os dois últimos parágrafos do prompt atual.
  Os três critérios e as notas de 0 a 5 não mudam pelo prompt: fazem parte do formato e da constituição
  (Princípio II). O sentido das escalas ("5 = muito barato") está na parte editável, e a tela o mostra
  fixo. O risco de os dois divergirem foi aceito.
- **Limite de 10.000 caracteres**: folga ampla sobre o prompt atual, que tem menos de 1.000.
- **Teste fora da produção**: é um procedimento, não um bloqueio. O sistema não verifica se foi feito
  nem copia prompts entre ambientes.
- **Quem pode mudar o prompt**: qualquer membro do Laboratório, sem aprovação de outro.
- **Mudança na parte fixa**: só acontece com uma nova publicação do sistema e não cria versão do prompt.
  Para saber qual texto fixo uma avaliação usou, a TI compara a data dela com o histórico do código e
  das publicações.
- **Visibilidade da versão**: o número da versão aparece só no admin, não ao autor da ideia.
- **Avaliações antigas**: o texto do prompt nunca mudou desde a sua criação; por isso, todas podem ser
  ligadas à versão inicial.
- **Documentação vigente**: é a lista de FR-324. São histórico, e podem manter o nome antigo: tarefas,
  planos, pesquisas, checklists, diferenças do redesign, relatórios de validação, ADRs antigos, a
  cópia do modelo visual e as sessões datadas de "Clarifications". A spec 001 registra a mudança numa
  nova sessão.
- **Membros iniciais do Laboratório**: a configuração `LAB_INITIAL_MEMBERS` continua. Ela concede o
  perfil Laboratório, não o acesso ao admin em si.
- **Primeiro membro do Laboratório**: será um membro especial, que nunca será desativado. É um
  compromisso de operação, não um bloqueio do sistema; FR-306 cobre o caso de ele falhar. O e-mail
  será definido depois, na configuração da produção, e não é necessário para o desenvolvimento.
- **Acesso da TI à infraestrutura**: o acesso direto ao banco, aos arquivos e às cópias de segurança
  segue os controles do TRE-PI e fica fora desta funcionalidade. Foi decidido não citá-lo na página de
  privacidade, que descreve quem vê os dados pelo sistema. Um texto excluído do prompt pode permanecer
  nas cópias de segurança até elas expirarem.

## Fora do escopo

- Testar um prompt dentro do admin, antes de ativá-lo.
- Editar no admin o modelo de IA ou outras configurações da IA.
- Refazer avaliações antigas quando o prompt mudar.
- Novas telas do Castanha: tudo acontece no admin já existente.
