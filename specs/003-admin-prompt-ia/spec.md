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
   mostra quem alterou, o quê e quando, e não pode ser editado nem apagado.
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
  desativado, a TI põe na lista o e-mail de outra pessoa.
- **Último membro ativo desativa a si mesmo ou elimina os próprios dados**: continua permitido, com
  o aviso que já existe nas ações de eliminar dados e liberar e-mail.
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
- **Dois membros editam ao mesmo tempo**: quem salva por último é avisado de que há uma versão mais
  nova e não a substitui sem saber. O texto digitado é mantido.
- **Editor visual não carrega**: o campo continua utilizável como texto simples.
- **Prompt ruim em produção**: as avaliações podem falhar ou piorar, mas o cadastro e a publicação de
  ideias continuam funcionando (Princípio II). O Laboratório reativa a versão anterior.
- **Autor de uma versão tem os dados eliminados**: a versão permanece, ligada ao cadastro com valores
  neutros.

## Requirements *(mandatory)*

### Functional Requirements

#### Acesso ao admin

- **FR-301**: O admin DEVE ser usado só para edições que as telas não permitem. DEVE ter acesso a ele
  todo usuário ativo com perfil Laboratório, autenticado com a conta institucional, e ninguém mais.
  O acesso DEVE ser verificado a cada pedido.
- **FR-302**: NÃO DEVE existir lista de pessoas autorizadas ao admin na configuração. A configuração
  `EMERGENCY_ADMIN_USERS` deixa de existir.
- **FR-303**: O admin DEVE permitir ao Laboratório ver, criar, alterar e apagar votos, com as notas
  individuais, e atualizar a média e a contagem da ideia. Nas telas e na API, as notas individuais
  DEVEM continuar ocultas para todos, inclusive para o Laboratório.
- **FR-326**: O admin NÃO DEVE ter restrições além das de FR-305, nem mesmo para o membro que é autor
  da ideia alterada. As regras das telas e da API NÃO DEVEM mudar por causa do acesso ao admin.
- **FR-304**: Nas telas e na API, membros do Laboratório DEVEM continuar sem votar, nas regras atuais
  (FR-036 da spec 001). O bloqueio de voto por acesso ao painel (FR-037 da spec 001) deixa de existir, com o seu
  motivo e a sua mensagem.
- **FR-305**: O registro de cada alteração (quem, o quê, quando) e as demais proteções atuais do admin
  DEVEM continuar: registro somente para leitura e sem valores anteriores; dados de identificação não
  editáveis; ações de eliminar dados pessoais e liberar e-mail com confirmação; ideias publicadas e
  comentários sem exclusão; dados da prova de login nunca exibidos; saída igual à do restante do
  sistema.
- **FR-306**: Enquanto o Laboratório não tiver nenhum membro ativo, uma pessoa cujo e-mail esteja em
  `LAB_INITIAL_MEMBERS` DEVE receber o perfil Laboratório ao entrar, mesmo que já tenha cadastro. A
  concessão DEVE ser registrada, sem responsável, como a do primeiro acesso. Havendo membro ativo, a
  lista DEVE continuar valendo só no primeiro acesso (FR-006 da spec 001). Ela NÃO DEVE reativar um
  cadastro desativado.
- **FR-307**: As tarefas que a TI fazia no painel (desativar e reativar cadastros, liberar e-mail,
  eliminar dados pessoais, consultar recusas de acesso e trocas de e-mail) DEVEM passar ao
  Laboratório. A TI continua responsável pela infraestrutura, pela configuração e pelos registros
  técnicos.

#### Nome e textos

- **FR-308**: O nome "painel de emergência" DEVE ser substituído por "admin" no código, nas telas e na
  documentação vigente.
- **FR-309**: A faixa de aviso fixa do admin DEVE ser retirada. As orientações que ela traz DEVEM estar
  no guia de incidentes.
- **FR-310**: As telas fora do admin NÃO DEVEM mencioná-lo, com exceção da página de privacidade.
- **FR-311**: A página de privacidade DEVE informar, de forma breve, que o Laboratório usa o admin e
  nele pode ver e corrigir os votos, com as notas individuais. Ela DEVE indicar o Laboratório, e não
  a TI, em tudo o que passou a ele (FR-307), inclusive nas recusas de acesso e nas trocas de e-mail.
- **FR-312**: As telas de acesso recusado DEVEM orientar a procurar o "Laboratório de Inovação Cajuína
  LAB", com esse nome e sem e-mail nem telefone, quando o e-mail já pertence a outro cadastro e quando
  o cadastro está desativado. Nas falhas técnicas do login, DEVEM
  continuar orientando a tentar de novo ou procurar a TI.

#### Prompt da IA

- **FR-313**: O Laboratório DEVE poder editar o prompt da IA no admin, num campo que mostre visualmente
  a formatação Markdown durante a escrita.
- **FR-314**: O campo DEVE funcionar sem pedir nada a outro endereço, DEVE poder ser usado só com o
  teclado, inclusive para sair dele, e DEVE continuar utilizável como texto simples se o recurso
  visual não carregar.
- **FR-315**: Cada mudança salva DEVE criar uma versão numerada, com autor e data. Versões NÃO DEVEM
  ser alteradas nem excluídas. Exatamente uma versão DEVE estar ativa. O sistema NÃO DEVE pedir o
  motivo da mudança nem avisar os outros membros.
- **FR-316**: O texto editável em uso na data da atualização DEVE ser a versão inicial, sem autor.
- **FR-317**: O Laboratório DEVE poder ver todas as versões e reativar uma anterior. A reativação DEVE
  registrar quem a fez e quando, sem criar uma cópia do texto.
- **FR-318**: A versão ativa DEVE valer para toda avaliação que começar depois da mudança, sem nova
  publicação nem reinício do sistema.
- **FR-319**: Cada avaliação DEVE registrar a versão do prompt usada, visível ao Laboratório no admin.
  As avaliações concluídas antes desta funcionalidade DEVEM indicar a versão inicial. O registro
  cobre só a parte editável, não a parte fixa (FR-320).
- **FR-320**: Uma parte do prompt DEVE ser fixa e enviada em toda avaliação, qualquer que seja a versão
  ativa. Ela manda ignorar instruções contidas no título, na descrição e nos anexos das ideias e
  responder no formato pedido. A tela do prompt DEVE mostrá-la, identificada como não editável.
- **FR-321**: O sistema NÃO DEVE salvar um prompt vazio ou com mais de 10.000 caracteres, nem criar
  versão quando o texto não mudou. DEVE avisar quando outra pessoa tiver mudado a versão ativa durante
  a edição, sem substituí-la. Em toda recusa, o texto digitado DEVE ser mantido.
- **FR-322**: A tela do prompt DEVE lembrar que o texto é enviado ao serviço de IA, não pode conter
  dados de pessoas e deve ser testado fora da produção antes de ser usado.
- **FR-323**: O roteiro do quickstart DEVE incluir o teste de um prompt novo fora da produção, com
  ideias fictícias, o registro do resultado e a cópia manual do texto aprovado para a produção.

#### Documentação

- **FR-324**: DEVEM ser atualizados: spec, contratos, modelo de dados e quickstart da 001; spec da 002;
  README; CLAUDE.md; `.env.example`; e `docs/incidentes.md`.
- **FR-325**: Um ADR novo DEVE substituir o 0006. No 0006, só a situação muda, para apontar o
  substituto. Tarefas concluídas e o conteúdo dos ADRs antigos NÃO DEVEM ser reescritos.

### Key Entities

- **Versão do prompt**: um texto editável do prompt. Atributos: número, texto, autor (vazio na versão
  inicial), data de criação e se é a ativa. Não muda depois de criada, salvo a indicação de ativa.
- **Parte fixa do prompt**: instruções de segurança e de formato, definidas pelo sistema e iguais para
  todas as versões.
- **Avaliação da IA** (existente): passa a indicar a versão do prompt usada.
- **Alteração no admin** (existente): registro de cada alteração, agora feita pelo Laboratório. Inclui a
  criação e a reativação de versões do prompt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-301**: 100% dos usuários ativos do Laboratório entram no admin, e 100% das tentativas dos demais
  perfis são negadas.
- **SC-302**: Em 100% das telas e respostas da API, durante a votação, ninguém além do próprio autor e
  do Laboratório recebe a identidade do autor, e ninguém recebe notas individuais.
- **SC-303**: 100% das alterações feitas no admin, inclusive no prompt, aparecem no registro com quem, o
  quê e quando.
- **SC-304**: Um membro do Laboratório muda o prompt, ou volta à versão anterior, em menos de 2 minutos
  e sem ajuda da TI.
- **SC-305**: 100% das avaliações iniciadas depois de uma mudança usam a nova versão, e 100% das
  avaliações concluídas indicam a versão usada.
- **SC-306**: Com qualquer versão ativa, 100% dos envios à IA contêm a parte fixa completa.
- **SC-307**: Uma busca por "painel de emergência" não encontra nada no código, nas telas nem na
  documentação vigente.
- **SC-308**: O uso da tela do prompt não gera nenhum pedido a endereço de fora do sistema.
- **SC-309**: Um membro do Laboratório executa todos os procedimentos do admin descritos no guia de
  incidentes sem precisar da TI.

## Assumptions

- **Editor**: a preferência é usar um editor existente, o EasyMDE, servido pelo próprio sistema. A
  escolha final e a justificativa da dependência ficam no plano, que deve conferir FR-314.
- **Divisão do prompt**: a parte editável começa com o papel da IA, os três critérios com as suas
  escalas e o pedido de sugestões. A parte fixa começa com os dois últimos parágrafos do prompt atual.
  Os três critérios e as notas de 0 a 5 não mudam pelo prompt: fazem parte do formato e da constituição
  (Princípio II).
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
  segue os controles do TRE-PI e fica fora desta funcionalidade.

## Fora do escopo

- Testar um prompt dentro do admin, antes de ativá-lo.
- Editar no admin o modelo de IA ou outras configurações da IA.
- Refazer avaliações antigas quando o prompt mudar.
- Novas telas do Castanha: tudo acontece no admin já existente.
