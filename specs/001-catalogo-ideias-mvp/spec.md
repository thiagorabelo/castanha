# Feature Specification: Catálogo de Ideias de Inovação do TRE-PI — MVP

**Feature Branch**: `001-catalogo-ideias-mvp`

**Created**: 2026-12-16

**Status**: Draft

**Input**: User description: "Catálogo de Ideias de Inovação do TRE-PI — MVP: catálogo interno, de participação voluntária, onde qualquer servidor cadastra uma ideia, recebe uma orientação inicial gerada por IA, e a comunidade do TRE avalia e discute. As ideias mais bem avaliadas são levadas pelo Laboratório de Inovação à gestão e à presidência." (descrição completa fornecida pelo solicitante, com perfis, jornadas, ciclo de vida, regras de anonimato, restrições e itens fora do escopo)

## Visão geral

Servidores do TRE-PI têm ideias de inovação, mas não há lugar para registrá-las, discuti-las e dar visibilidade a elas. O catálogo forma um banco de ideias com evidência de apoio da comunidade (por exemplo: "500 servidores avaliaram esta ideia com nota alta"), para que a gestão decida o que priorizar. Propor uma ideia não significa que ela será executada.

A participação é voluntária. Por isso, cadastrar e avaliar devem ser rápidos e intuitivos, sem cara de sistema burocrático.

### Perfis

- **Servidor**: qualquer pessoa que entra com a conta institucional. Cadastra ideias, avalia, comenta e consulta o catálogo.
- **Laboratório de Inovação** (Laboratório): curadores. Gerenciam o andamento das ideias, moderam conteúdo, levam ideias à gestão, concedem acesso ao perfil Gestão e incluem ou removem membros do próprio Laboratório.
- **Gestão**: alta gestão e presidência. Acessam um painel próprio com indicadores e podem, por iniciativa própria, marcar uma ideia como Priorizada. O acesso é concedido pelo Laboratório dentro do sistema.

Todo membro do Laboratório e da Gestão também é Servidor e pode cadastrar e comentar como qualquer outro. A Gestão também avalia (vota); o Laboratório não vota, porque vê o autor durante a avaliação.

### Ciclo de vida da ideia

Rascunho → Em avaliação → Avaliação encerrada → Levada à gestão → Priorizada → Em execução → Implantada

Uma ideia pode também ser **Arquivada** a partir de "Avaliação encerrada" ou de "Levada à gestão".

Uma ideia chega à gestão por dois caminhos, que coexistem:

- **Gestão provocada**: o Laboratório leva a ideia à gestão (status "Levada à gestão"), e a Gestão decide depois.
- **Gestão por iniciativa própria**: a Gestão encontra a ideia no painel ou no catálogo e a marca diretamente como **Priorizada**, a partir de "Em avaliação", "Avaliação encerrada" ou "Levada à gestão". Se a votação estiver aberta, ela é encerrada no mesmo ato.

| Status | Quem leva a ideia a ele | Quem vê | Votos | Autor visível a terceiros |
|--------|------------------------|---------|-------|---------------------------|
| Rascunho | Autor, ao cadastrar | Só o autor | Não | — |
| Em avaliação | Autor, ao publicar (ou Laboratório, ao desfazer o encerramento) | Todos | Abertos | Só ao Laboratório; a todos se a votação foi reaberta |
| Avaliação encerrada | Laboratório | Todos | Encerrados | Sim |
| Levada à gestão | Laboratório | Todos | Encerrados | Sim |
| Priorizada | Laboratório ou Gestão | Todos | Encerrados | Sim |
| Em execução | Laboratório | Todos | Encerrados | Sim |
| Implantada | Laboratório | Todos | Encerrados | Sim |
| Arquivada | Laboratório | Todos | Encerrados | Sim |

## Clarifications

### Session 2026-12-16

- Q: Durante a votação, o Laboratório e a Gestão devem poder ver quem é o autor da ideia? → A: O Laboratório vê o autor; a Gestão e os demais servidores não veem. (Incorporado ao Princípio III na constituição 1.2.0.)
- Q: Na página da ideia, deve aparecer quantas estrelas cada pessoa deu, ou só a lista de nomes de quem avaliou? → A: Só os nomes; a nota individual não aparece para ninguém.
- Q: Quem define quais servidores fazem parte do Laboratório de Inovação? → A: Os próprios membros do Laboratório, por uma tela no sistema; os primeiros membros são definidos na instalação.
- Q: Depois que a votação de uma ideia termina, os servidores ainda podem comentar nela? → A: Sim, até "Priorizada"; em "Em execução", "Implantada" e "Arquivada" a discussão fica somente para leitura.
- Q: Se o Laboratório ou a Gestão mudar o status de uma ideia por engano, deve ser possível desfazer essa mudança no sistema? → A: Sim, só o Laboratório, voltando ao status anterior com justificativa; inclui reabrir a votação, mas o autor continua revelado.
- Q: Membros do Laboratório podem votar nas ideias? → A: Não. Enquanto forem do Laboratório, não votam nem mudam voto (coerente com a justificativa do Princípio III).
- Q: O sistema deve remover os metadados dos anexos (autor do PDF, EXIF de fotos) antes de mostrá-los aos outros? → A: Sim, de PDF e imagem; vídeo não é limpo, e o autor é avisado no envio.
- Q: Um membro do Laboratório que é autor de uma ideia pode fazer a curadoria dela? → A: Sim, mas o registro da ação indica que foi feita pelo próprio autor da ideia.
- Q: Os anexos devem passar por antivírus antes de ficarem disponíveis a outros servidores? → A: Não neste MVP; fica como desejo para uma versão futura, pois depende de informações ainda não disponíveis.
- Q: O nome original do arquivo anexado deve aparecer para os outros servidores? → A: Não. Os outros veem um nome gerado pelo sistema (por exemplo, um identificador aleatório); o autor e o Laboratório veem o nome original.

### Session 2026-12-18

- Q: O sistema deve ter uma área administrativa técnica (`/admin`), e quem a usa pode ver o autor de ideias em votação e as notas individuais? → A: Sim, como painel de emergência para modificações não previstas, direto nos dados. Só pessoas da TI definidas na configuração entram, com a conta institucional; elas podem ver todos os dados, e cada alteração fica registrada.
- Q: O que acontece quando não é possível remover os metadados de um PDF ou de uma imagem (por exemplo, PDF com senha ou arquivo corrompido)? → A: O envio é recusado na hora, com mensagem que explica o motivo e como corrigir.
- Q: Quem saiu do Laboratório pode votar em ideias que já estavam em votação enquanto era membro? → A: Não. Só vota em ideias publicadas depois da sua saída; nas anteriores, não vota nem muda voto.
- Q: O que o sistema faz quando o próprio autor escreve algo que o identifica no título, na descrição ou no conteúdo visível de um anexo? → A: Mostra um aviso fixo, sem clique extra, no formulário e nos anexos, para não incluir nome nem dados pessoais. O que o autor escrever é responsabilidade dele e não conta como vazamento.
- Q: Por quanto tempo o sistema guarda os e-mails de notificação já enviados? → A: O registro inteiro é apagado 90 dias após o envio, com prazo ajustável na configuração.
- Q: Quem tem acesso ao painel de emergência pode votar? → A: Não, enquanto tiver o acesso, porque pode ver o autor. (Decidido durante a atualização do plano.)
- Q: Por quanto tempo ficam guardados ideias publicadas, votos, comentários e registros de auditoria? → A: Enquanto o catálogo existir; a regra é revista quando o TRE-PI indicar a norma aplicável. (Revisão do checklist de segurança, CHK003.)
- Q: O que acontece com os e-mails que nunca foram entregues? → A: São apagados 90 dias após a criação, com o mesmo prazo ajustável dos enviados. (CHK003.)
- Q: Como os servidores são informados sobre os dados tratados e quem os vê? → A: Por uma página de privacidade com link no rodapé e por textos curtos no contexto (votação e cadastro), sem clique extra. (CHK005.)
- Q: Como são atendidos os pedidos de acesso, correção e eliminação de dados? → A: Pelo canal do encarregado de dados do TRE-PI, indicado na página de privacidade; não há tela própria no MVP. (CHK006.)
- Q: O que fazer com um PDF assinado digitalmente? → A: Aceitar, remover a assinatura digital e avisar o autor no envio. (CHK010.)
- Q: No painel, a Gestão vê só as notas da IA ou também as sugestões? → A: Só as notas. (CHK012.)
- Q: Quem é da Gestão pode priorizar a própria ideia? → A: Sim, e o registro indica que a ação foi feita pelo próprio autor. (CHK026.)
- Q: O status de uma ideia ocultada pode mudar? → A: Não; é preciso restaurá-la antes. (CHK027.)
- Q: Por quanto tempo vale uma sessão já aberta? → A: No máximo 8 horas, com prazo ajustável na configuração; em caso urgente, a TI desativa a pessoa na hora pelo painel de emergência. (CHK030.)
- Q: O que fazer se a autoria for exposta antes da hora ou se dados pessoais chegarem à IA por falha do sistema? → A: Seguir um procedimento documentado (conter, registrar, comunicar); o sistema permite desligar a IA pela configuração. (CHK033.)
- Q: Como tratar a dedução do autor por pistas combinadas? → A: O risco é aceito e informado na página de privacidade. (CHK034.)
- Q: O serviço de IA do TRE repassa o conteúdo a provedores externos? → A: Sim. Os servidores são informados disso antes de enviar a ideia. (CHK035.)
- Q: Quem aceita o risco de não haver antivírus no MVP? → A: A TI do TRE-PI, com registro antes da implantação. (CHK036.)
- Q: A ideia vai para a IA automaticamente ao salvar ou só quando o autor pedir? → A: Só quando o autor pedir: por uma caixa já marcada no formulário, que ele pode desmarcar, ou por um botão na página do rascunho, fora da edição. (Revisão do checklist de segurança.)
- Q: O que acontece com um pedido de avaliação da IA ainda não iniciado quando o autor edita a ideia? → A: A edição cancela o pedido; o autor pode pedir de novo. (Análise de consistência.)
- Q: O que acontece com a avaliação se a IA ficar fora do ar por muito tempo, ou se ela falhar depois da publicação? → A: Com a IA fora do ar, o pedido continua pendente até ela voltar. Se a avaliação falhar por outro motivo, o autor pode tentar de novo, mesmo com a ideia já publicada. (Análise de consistência.)
- Q: E se a IA responder a outras ideias, mas sempre exceder o tempo com a mesma? → A: Depois de 3 ciclos seguidos de tentativas, a avaliação fica como "falhou", e o autor pode tentar de novo. (Análise de consistência.)
- Q: O que acontece quando alguém entra com uma conta institucional de setor, usada por várias pessoas? → A: É proibido; só contas pessoais podem usar o catálogo. A TI desativa as contas de setor quando forem identificadas.
- Q: Ao clicar em "Sair", o sistema encerra só o acesso ao catálogo ou também a conta institucional aberta no navegador? → A: Só o catálogo. A tela de saída avisa que a conta institucional continua aberta e que, em computador compartilhado, é preciso sair dela também. (Revertida em 2026-12-21.)
- Q: O que o sistema faz quando alguém tenta entrar com uma conta que não é do TRE-PI? → A: Recusa, explica que só a conta institucional é aceita e oferece entrar com outra conta. Registra data, hora e e-mail recusado, para a TI investigar.
- Q: Por quanto tempo fica guardado o registro das tentativas de acesso recusadas? → A: 90 dias, com exclusão automática e prazo ajustável na configuração.
- Q: O que o sistema garante se o TRE trocar o serviço de login quando já houver pessoas cadastradas? → A: A migração fica fora do MVP, mas o sistema se protege: se o e-mail já pertence a um usuário cadastrado com outra identificação, recusa a entrada, orienta a procurar a TI e não cria um segundo usuário.
- Q: O que a TI faz quando alguém é recusado porque o e-mail já pertence a um usuário com outra identificação? → A: Depois de conferir o caso, usa uma ação do painel de emergência que libera o e-mail: o cadastro antigo fica desativado, com ideias e votos mantidos, e a pessoa entra como usuário novo. (CHK050.)
- Q: O que acontece quando a TI elimina os dados de alguém que ainda tem conta institucional ativa? → A: A eliminação também desativa o cadastro, para que os dados não voltem no acesso seguinte. A pessoa é informada disso antes. (CHK053.)
- Q: Na eliminação, o que acontece com os e-mails de notificação ainda guardados? → A: Os destinados à pessoa são apagados na hora. Os enviados a outros que citam o nome dela são apagados no prazo normal. (CHK052.)
- Q: O que acontece com os rascunhos de quem tem o cadastro desativado por uma dessas ações? → A: A eliminação de dados os apaga, com os arquivos, porque ninguém mais os vê. Ao liberar o e-mail, eles são mantidos. (Análise de consistência.)
- Q: O que acontece com os perfis Laboratório e Gestão de quem tem os dados eliminados? → A: São retirados, com registro. Se a pessoa for reativada, só voltam por nova concessão. (Análise de consistência.)
- Q: O que fazer com os votos e comentários que uma conta de setor fez antes de ser identificada? → A: São mantidos, e a TI pode corrigi-los caso a caso. O risco é aceito pela TI, com registro antes da implantação. (CHK043.)

### Session 2026-12-21

- Q: Qual serviço de login o catálogo usa: o login único do TRE-PI (Keycloak), a conta Google institucional ou qualquer um dos dois, conforme a instalação? → A: Só o login único do TRE-PI (Keycloak). O Google Workspace deixa de ser uma opção, porque não permite encerrar a sessão da conta ao sair do catálogo, e a nova saída (trabalho seguinte) depende disso. Ainda não há usuários reais, então não há migração. (ADR 0007.)
- Q: Ao clicar em "Sair", o sistema encerra só o acesso ao catálogo ou também a conta institucional aberta no navegador? → A: Os dois. Antes, uma tela do catálogo avisa que sair encerra também a conta institucional e as sessões em outros sistemas, com "Confirmar" e "Cancelar". Encerrar só o catálogo deixava a conta aberta em computador compartilhado, e a entrada seguinte não pedia senha. (Reverte a resposta de 2026-12-18.)
- Q: E se a sessão do catálogo já tiver expirado quando a pessoa confirma a saída? → A: O serviço de login pode mostrar a sua própria tela de confirmação. É aceito.
- Q: Para onde a pessoa vai depois de sair? → A: Para a nova página inicial pública, que apresenta o sistema, tem o botão "Entrar" e, nesse caso, mostra "Você saiu". Ela substitui a tela de saída. O catálogo passa a ter endereço próprio, e abrir a página inicial sem sessão não inicia o login.
- Q: O "Sair" do painel de emergência é diferente? → A: Não. Segue o mesmo fluxo.
- Q: O Laboratório tem como encontrar as ideias ocultadas para restaurá-las? → A: Sim. No catálogo, só o Laboratório vê a opção "Mostrar também as ocultadas", desmarcada por padrão. (Análise de consistência.)
- Q: Que nome o sistema mostra às pessoas? → A: Castanha, no cabeçalho, no título das páginas, na página inicial, na de privacidade e no painel de emergência. "Catálogo" continua sendo o nome da tela com a lista de ideias. (Análise de consistência.)

### Session 2026-12-22

- Q: O cliente do Castanha no Keycloak do TRE-PI recebe uma configuração própria, com menos dados, ou segue o padrão dos demais sistemas? → A: Segue o padrão da equipe do Keycloak, com os escopos padrão do realm. Com isso, a prova de login traz também o CPF e o vínculo com o TRE da pessoa. O Castanha não pede configuração diferente.
- Q: O que o Castanha faz com o CPF e o vínculo com o TRE que chegam no login? → A: Não os copia para o cadastro, não os exibe e não os usa. Eles ficam guardados só na prova de login mantida com a sessão, que é necessária para encerrar a conta institucional na saída, e são apagados com ela. A decisão e o impacto na proteção de dados ficam registrados (FR-111). Não há condição de implantação própria para isso.
- Q: Como fica a condição de implantação que exigia confirmar que ninguém altera o próprio e-mail no Keycloak? → A: Vira risco aceito. No Keycloak do TRE-PI, a pessoa pode alterar o próprio e-mail, e não será pedida mudança à TI. Proteções que permanecem: o Keycloak proíbe e-mails repetidos, e o Castanha recusa e-mail que já pertence a outro usuário (FR-108).
- Q: O Castanha confere se o e-mail corresponde ao nome de usuário da conta (nome.sobrenome@domínio)? → A: Não. Pode haver exceções a esse padrão, e a conferência recusaria pessoas legítimas.
- Q: Quando a TI desativa uma pessoa ou libera o e-mail dela no painel de emergência, as sessões abertas dela também são apagadas na hora, como na eliminação de dados? → A: Sim. Desativar, liberar o e-mail e eliminar os dados apagam as sessões na hora, com a prova de login que elas guardam (FR-111).
- Q: A regra do FR-111 vale só para o CPF e o vínculo com o TRE ou para qualquer dado a mais que o Keycloak enviar? → A: Para qualquer dado além dos de FR-002, inclusive os que o realm passar a enviar no futuro. CPF e vínculo são exemplos.
- Q: Quando alguém entra com um e-mail diferente do que estava no cadastro, o Castanha registra a troca para a TI? → A: Sim. Só a pessoa e a data e hora, sem os e-mails antigo e novo, visível somente à TI no painel de emergência (FR-102, FR-103).

### Session 2026-12-30

Mudanças trazidas pela [spec 003](../003-admin-prompt-ia/spec.md). As sessões anteriores não foram reescritas; onde houver diferença, vale esta.

- Q: Quem usa o `/admin/`? → A: Só o Laboratório, pelo perfil, sem lista de autorizados na configuração. O nome passa a ser "admin". A TI deixa de ser exceção ao anonimato do autor e deixa de ver as notas individuais. (FR-007; ADR 0011.)
- Q: Quem faz o que a TI fazia ali: desativar e reativar cadastros, liberar e-mail, eliminar dados pessoais e consultar recusas de acesso e trocas de e-mail? → A: O Laboratório. A TI continua responsável pela infraestrutura, pela configuração e pelos registros técnicos. Para retirar um e-mail da lista de FR-006, o Laboratório pede à TI antes de executar a ação.
- Q: Quem tem acesso ao admin pode votar? → A: Vale a regra do Laboratório (FR-036). O bloqueio próprio (FR-037) deixa de existir, e a TI sem o perfil Laboratório vota como qualquer servidor.
- Q: O que acontece se o Laboratório ficar sem nenhum membro ativo? → A: A lista de FR-006 volta a valer até que alguém dela entre e receba o perfil.
- Q: E se o prompt da IA, agora editado pelo Laboratório no admin, contiver dados de pessoas? → A: O procedimento de incidente passa a cobrir o caso (FR-106).
- Q: A produção precisa de algo novo? → A: Sim, da entrega dos arquivos estáticos do admin e do editor do prompt. Entra nas condições para a implantação.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Cadastrar uma ideia e receber orientação da IA (Priority: P1)

O servidor cadastra uma ideia com título, descrição e, se quiser, anexos (PDF, imagens ou vídeo) que demonstrem a ideia ou um protótipo. A ideia é salva como rascunho imediatamente. Se o autor quiser, a IA avalia a ideia em seguida, sem bloqueá-lo (a opção já vem marcada no formulário e pode ser desmarcada): atribui notas de 0 a 5 em custo, viabilidade técnica e execução, e sugere como melhorar a proposta. O autor recebe um e-mail quando a avaliação fica pronta. Enquanto a ideia é rascunho, o autor pode editá-la e pedir nova avaliação quantas vezes quiser. Quando estiver satisfeito, publica a ideia, que entra em avaliação pela comunidade e não pode mais ser editada.

**Why this priority**: sem ideias cadastradas e publicadas não há catálogo. É a jornada que gera todo o conteúdo do sistema e entrega valor ao autor (orientação para melhorar a proposta) mesmo antes de existir comunidade ativa.

**Independent Test**: um servidor entra, cadastra uma ideia com um anexo, recebe o e-mail de avaliação pronta, vê as notas e sugestões, edita a ideia, pede nova avaliação e publica. Pode ser testado sozinho: a ideia publicada aparece como "Em avaliação".

**Acceptance Scenarios**:

1. **Given** um servidor autenticado, **When** ele informa título e descrição e salva, **Then** a ideia é gravada como Rascunho na hora, visível só para ele; se a caixa de envio à IA estiver marcada (como vem por padrão), a avaliação é solicitada sem que ele precise esperar; se ele a desmarcou, nada é enviado à IA.
2. **Given** uma ideia em Rascunho com avaliação da IA solicitada, **When** a IA conclui a avaliação, **Then** o autor recebe um e-mail avisando, e a página da ideia mostra as três notas (0 a 5) e as sugestões, com aviso de que foram geradas automaticamente e são apenas uma orientação.
3. **Given** uma ideia em Rascunho, **When** o autor edita título, descrição ou anexos, **Then** as alterações são salvas e a avaliação anterior da IA aparece marcada como referente a uma versão anterior da ideia.
4. **Given** uma ideia em Rascunho, **When** o autor pede uma avaliação da IA, pelo botão na página da ideia ou salvando uma edição com a caixa marcada, **Then** uma nova avaliação é feita sobre o conteúdo atual e substitui a anterior na tela, se houver.
5. **Given** a IA indisponível ou lenta, **When** o servidor cadastra e publica uma ideia, **Then** o cadastro e a publicação funcionam normalmente; a avaliação da IA fica pendente, por quanto tempo for preciso, e é concluída quando a IA voltar.
6. **Given** uma ideia em Rascunho, **When** o autor publica, **Then** ela passa a "Em avaliação", aparece no catálogo sem identificar o autor e não pode mais ser editada.
7. **Given** um arquivo HTML ou de outro formato não permitido (inclusive um arquivo disfarçado com extensão de imagem), **When** o servidor tenta anexá-lo, **Then** o envio é recusado com mensagem clara dos formatos aceitos.
8. **Given** uma ideia publicada, **When** outro servidor abre a ideia, **Then** ele não vê as notas nem as sugestões da IA.

---

### User Story 2 - Avaliar ideias da comunidade (Priority: P2)

Qualquer servidor avalia uma ideia publicada com um único clique, escolhendo de 1 a 5 estrelas. Pode mudar o voto enquanto a avaliação estiver aberta. Todos veem a média, o número de votos e os nomes de quem avaliou.

**Why this priority**: o voto é a evidência de apoio que dá valor ao catálogo e embasa a decisão da gestão.

**Independent Test**: com uma ideia publicada (criada por outro usuário), um servidor clica em 4 estrelas, vê a média e a contagem atualizadas e o próprio nome na lista de avaliadores; muda para 5 estrelas; o autor da ideia não consegue votar.

**Acceptance Scenarios**:

1. **Given** uma ideia "Em avaliação" de outro servidor, **When** o servidor clica em uma das estrelas (1 a 5), **Then** o voto é registrado com esse único clique, sem confirmação adicional, e a média e a contagem são atualizadas.
2. **Given** um servidor que já votou numa ideia "Em avaliação", **When** ele clica em outra quantidade de estrelas, **Then** o voto anterior é substituído, sem contar duas vezes.
3. **Given** o autor de uma ideia, **When** ele abre a própria ideia, **Then** a opção de votar não está disponível e nenhuma tentativa de voto é aceita.
4. **Given** uma ideia com a avaliação encerrada (qualquer status após "Em avaliação"), **When** um servidor tenta votar ou mudar o voto, **Then** o voto não é aceito e a tela mostra a média e a contagem finais.
5. **Given** uma ideia com votos, **When** qualquer servidor abre a ideia, **Then** vê a média de estrelas, o número de votos e os nomes de quem avaliou.
6. **Given** um membro do Laboratório, **When** ele abre uma ideia "Em avaliação", **Then** a opção de votar não está disponível e nenhuma tentativa de voto ou de mudança de voto é aceita.

---

### User Story 3 - Discutir a ideia em comentários (Priority: P3)

Cada ideia publicada tem um espaço de discussão: qualquer servidor comenta e responde a comentários, identificado pelo nome. O autor da ideia participa como qualquer servidor, sem marcação de autoria. O autor recebe e-mail a cada novo comentário na sua ideia; quem comentou recebe e-mail a cada resposta ao seu comentário.

**Why this priority**: a discussão melhora as ideias e mostra engajamento, mas o catálogo já tem valor só com cadastro e votos.

**Independent Test**: um servidor comenta numa ideia publicada; o autor recebe e-mail; o autor responde ao comentário sem selo de autor; o primeiro servidor recebe e-mail da resposta.

**Acceptance Scenarios**:

1. **Given** uma ideia publicada, **When** um servidor escreve um comentário, **Then** o comentário aparece com o nome dele, e o autor da ideia recebe um e-mail.
2. **Given** um comentário existente, **When** outro servidor responde, **Then** a resposta aparece ligada ao comentário, e quem escreveu o comentário original recebe um e-mail.
3. **Given** uma ideia "Em avaliação", **When** o autor da ideia comenta ou responde, **Then** o comentário mostra só o nome dele, sem nenhuma indicação de que ele é o autor da ideia.
4. **Given** uma ideia "Em avaliação" cujo autor ainda não foi revelado, **When** qualquer e-mail de notificação é enviado a alguém que não é o autor, **Then** o e-mail não identifica o autor da ideia.
5. **Given** um servidor que comenta na própria ideia ou responde ao próprio comentário, **When** o comentário é salvo, **Then** ele não recebe e-mail sobre a própria ação.

---

### User Story 4 - Consultar o catálogo (Priority: P4)

O servidor navega pelas ideias publicadas: busca por texto no título e na descrição, ordena por avaliação ou por data de publicação, filtra por status e abre a página da ideia.

**Why this priority**: torna as ideias encontráveis e dá visibilidade. Uma listagem simples já existe com as jornadas anteriores; esta jornada acrescenta busca, ordenação e filtro.

**Independent Test**: com várias ideias publicadas em status diferentes, um servidor busca uma palavra, ordena por avaliação, filtra por "Priorizada" e abre uma ideia, vendo título, descrição, anexos, média, votos e comentários.

**Acceptance Scenarios**:

1. **Given** ideias publicadas, **When** o servidor busca um termo, **Then** a lista mostra as ideias cujo título ou descrição contém o termo, sem diferenciar maiúsculas, minúsculas e acentos.
2. **Given** a lista de ideias, **When** o servidor ordena por avaliação, **Then** as ideias aparecem da maior para a menor média; empates são desfeitos pelo maior número de votos.
3. **Given** a lista de ideias, **When** o servidor ordena por data de publicação, **Then** as mais recentes aparecem primeiro.
4. **Given** a lista de ideias, **When** o servidor filtra por um status, **Then** só aparecem ideias nesse status.
5. **Given** o catálogo, com ou sem busca, **When** o resultado é exibido, **Then** rascunhos nunca aparecem, ideias ocultadas pela moderação só aparecem a um membro do Laboratório que tenha pedido para vê-las (FR-050), e ideias "Em avaliação" cujo autor ainda não foi revelado não o mostram, conforme FR-060.
6. **Given** uma ideia com avaliação encerrada ou levada à gestão, **When** um servidor abre a página, **Then** o nome do autor é exibido.

---

### User Story 5 - Curadoria pelo Laboratório de Inovação (Priority: P5)

O Laboratório acompanha as ideias publicadas, encerra a avaliação quando julgar adequado, muda o status conforme o ciclo de vida, modera ideias e comentários, concede ou revoga o perfil Gestão e inclui ou remove membros do Laboratório. O autor recebe e-mail a cada mudança de status e a cada ocultação de conteúdo seu.

**Why this priority**: sem curadoria as ideias não avançam até a gestão; porém o catálogo já gera valor (registro, votos, discussão) antes dela.

**Independent Test**: um membro do Laboratório encerra a avaliação de uma ideia (o autor passa a aparecer e recebe e-mail), leva-a à gestão, oculta um comentário com justificativa (o autor do comentário é avisado) e concede o perfil Gestão a um servidor.

**Acceptance Scenarios**:

1. **Given** uma ideia "Em avaliação", **When** o Laboratório encerra a avaliação, **Then** a ideia passa a "Avaliação encerrada", os votos ficam congelados, o autor passa a ser exibido e recebe um e-mail.
2. **Given** uma ideia "Em avaliação", **When** o Laboratório a leva diretamente à gestão, **Then** a avaliação é encerrada no mesmo ato, a ideia passa a "Levada à gestão", o autor passa a ser exibido e recebe um e-mail.
3. **Given** uma ideia em qualquer status após a publicação, **When** o Laboratório tenta uma mudança fora do ciclo de vida (por exemplo, de "Avaliação encerrada" para "Implantada", ou arquivar a partir de "Priorizada"), **Then** a mudança é recusada.
4. **Given** uma ideia cuja votação foi encerrada por engano, **When** o Laboratório desfaz a última mudança informando uma justificativa, **Then** a ideia volta a "Em avaliação", os votos anteriores são mantidos, novos votos e mudanças de voto voltam a ser aceitos, o autor continua visível a todos, a justificativa fica registrada e o autor recebe um e-mail.
5. **Given** uma ideia priorizada pela Gestão, **When** o Laboratório desfaz a mudança com justificativa, **Then** a ideia volta ao status em que estava antes da priorização.
6. **Given** uma ideia "Em avaliação" que nunca teve a votação encerrada, **When** o Laboratório tenta desfazer a publicação, **Then** a ação não está disponível.
7. **Given** um comentário ofensivo ou fora do tema, **When** o Laboratório o oculta informando uma justificativa, **Then** o comentário deixa de ser exibido (as respostas continuam visíveis, com a indicação de que o comentário original foi ocultado pela moderação), a justificativa fica registrada e o autor do comentário recebe um e-mail com ela.
8. **Given** uma ideia publicada, **When** o Laboratório a oculta com justificativa, **Then** ela some do catálogo e das buscas para os demais usuários, a justificativa fica registrada e o autor recebe um e-mail com ela.
9. **Given** uma tentativa de ocultar conteúdo sem justificativa, **When** o Laboratório confirma, **Then** a ação é recusada.
10. **Given** um conteúdo ocultado, **When** o Laboratório o restaura, **Then** ele volta a ser exibido e a restauração fica registrada.
11. **Given** um servidor, **When** o Laboratório lhe concede o perfil Gestão, **Then** ele passa a acessar o painel da Gestão; **When** o Laboratório revoga, **Then** ele perde o acesso a partir da próxima ação.
12. **Given** um servidor, **When** um membro do Laboratório o inclui no Laboratório, **Then** ele passa a ter as funções de curadoria; **When** um membro o remove, **Then** ele perde essas funções a partir da próxima ação.
13. **Given** o Laboratório com um único membro, **When** alguém tenta removê-lo, **Then** a remoção é recusada.
14. **Given** uma ideia "Em avaliação", **When** um membro do Laboratório a consulta, **Then** ele vê as notas e sugestões da IA e o nome do autor.

---

### User Story 6 - Painel da Gestão (Priority: P6)

A alta gestão e a presidência acessam um painel com o ranking das ideias, a quantidade de ideias por status, os números de participação no período e as notas da IA ao lado da nota da comunidade. Por iniciativa própria, sem depender do Laboratório, a Gestão pode marcar uma ideia como Priorizada.

**Why this priority**: é o destino final das ideias, mas depende de existirem ideias publicadas, votadas e curadas.

**Independent Test**: um usuário com perfil Gestão abre o painel, escolhe um período e vê ranking, contagem por status, participação e notas da IA comparadas à nota da comunidade; um servidor sem o perfil não acessa o painel.

**Acceptance Scenarios**:

1. **Given** um usuário com perfil Gestão, **When** ele abre o painel, **Then** vê o ranking das ideias publicadas (média de estrelas e número de votos), ordenado pela média e, em caso de empate, pelo número de votos.
2. **Given** o painel aberto, **When** o usuário escolhe um período, **Then** vê, nesse período, o número de ideias publicadas, votos, comentários e participantes distintos.
3. **Given** o painel aberto, **When** o usuário consulta a distribuição por status, **Then** vê a quantidade de ideias publicadas em cada status.
4. **Given** uma ideia no ranking, **When** o usuário a consulta no painel, **Then** vê as três notas da IA (custo, viabilidade técnica e execução) lado a lado com a média da comunidade, com aviso de que as notas da IA são automáticas e apenas uma orientação; se não houver avaliação da IA, vê a indicação "sem avaliação da IA".
5. **Given** uma ideia "Em avaliação" no ranking, cujo autor ainda não foi revelado, **When** o painel é exibido a um usuário com perfil Gestão que não é do Laboratório nem é o autor da ideia, **Then** o autor não aparece.
6. **Given** um servidor sem o perfil Gestão nem o perfil Laboratório, **When** ele tenta acessar o painel, **Then** o acesso é negado.
7. **Given** uma ideia "Em avaliação", "Avaliação encerrada" ou "Levada à gestão", **When** um usuário com perfil Gestão a marca como Priorizada e confirma, **Then** a ideia passa a "Priorizada", a votação é encerrada se ainda estava aberta, o autor passa a ser exibido, o autor recebe um e-mail e o Laboratório é avisado por e-mail de que a Gestão priorizou a ideia.
8. **Given** uma ideia em "Priorizada", "Em execução", "Implantada" ou "Arquivada", **When** um usuário com perfil Gestão tenta priorizá-la, **Then** a ação não está disponível.
9. **Given** um usuário com perfil Gestão, **When** ele tenta qualquer outra mudança de status, **Then** a mudança é recusada.

---

### Edge Cases

- **IA indisponível, lenta ou com resposta inválida**: a ideia continua salva e publicável; com a IA indisponível ou lenta, a avaliação fica "pendente" até ela voltar; com resposta inválida, pedido recusado ou demora repetida só com essa ideia, fica "falhou" e o autor pode pedir nova tentativa (FR-027). Uma resposta fora do formato esperado (por exemplo, nota fora de 0 a 5) é descartada e tratada como falha.
- **Publicação antes de a IA terminar**: a publicação é permitida; a avaliação em andamento é concluída e associada à ideia publicada, e o autor recebe o e-mail normalmente.
- **Pedidos repetidos de avaliação**: enquanto houver uma avaliação em andamento para a ideia, um novo pedido não cria outra; o autor vê que a avaliação está em andamento.
- **Edição com a avaliação pedida, mas ainda não iniciada**: o pedido é cancelado, a tela informa isso e nada é enviado à IA sem novo pedido (FR-015).
- **Edição durante uma avaliação já iniciada**: o resultado é exibido marcado como referente a uma versão anterior da ideia.
- **Anexo que a IA não consegue interpretar** (por exemplo, vídeo): a avaliação é feita com o que a IA consegue ler, e o resultado informa quais anexos não foram considerados.
- **Arquivo disfarçado** (conteúdo HTML ou executável com extensão de imagem ou PDF): recusado, pois o tipo é verificado pelo conteúdo do arquivo.
- **PDF ou imagem cujos metadados não podem ser removidos** (por exemplo, PDF com senha ou arquivo corrompido): o envio é recusado com mensagem que explica o motivo e como corrigir; nada é gravado (FR-028).
- **PDF assinado digitalmente**: é aceito sem a assinatura digital, e o autor é avisado no envio (FR-028).
- **Anexo acima do limite de tamanho ou de quantidade**: recusado com mensagem que informa o limite.
- **Anexo com o nome do autor no nome do arquivo** (por exemplo, "proposta_joao_silva.pdf"): os demais usuários veem só um nome gerado pelo sistema (FR-029).
- **Anexo com o nome do autor nos metadados** (PDF ou imagem): os metadados são removidos antes de o arquivo ser exibido a outros. Os metadados de vídeos não são removidos, e o autor é avisado disso no envio (FR-028).
- **Autor escreve algo que o identifica** no título, na descrição ou no conteúdo visível de um anexo: o sistema não detecta nem impede; a responsabilidade é do autor, orientado pelo aviso fixo do formulário e dos anexos (FR-010).
- **Comentário enviado depois que a ideia passou a "Em execução" com a página aberta**: o comentário é recusado e a tela informa que a discussão foi encerrada.
- **Voto em ideia cuja avaliação foi encerrada enquanto a página estava aberta**: o voto é recusado e a tela é atualizada com a situação final.
- **Ex-membro do Laboratório abre uma ideia publicada antes da sua saída**: a opção de votar não está disponível, a tela informa o motivo e nenhuma tentativa de voto é aceita (FR-036).
- **Pessoa da TI sem o perfil Laboratório abre uma ideia em votação**: pode votar como qualquer servidor e não vê o autor (FR-007).
- **Ideia com poucos votos no topo do ranking**: a contagem de votos é sempre exibida ao lado da média, para que o leitor pondere.
- **Ideia sem votos**: exibe "sem avaliações" em vez de média zero e fica no fim da ordenação por avaliação.
- **Comentário ocultado com respostas**: as respostas permanecem; o lugar do comentário mostra "comentário ocultado pela moderação".
- **Ideia ocultada**: votos e comentários são preservados; nada é apagado. Se restaurada, volta com tudo.
- **Tentativa de mudar o status de uma ideia ocultada**: a mudança é recusada, com a informação de que é preciso restaurar a ideia antes (FR-071).
- **Servidor desligado ou sem acesso à conta institucional**: deixa de entrar no sistema, e uma sessão já aberta termina em até 8 horas (FR-009). Se tinha os perfis Laboratório ou Gestão, eles ficam sem efeito e podem ser retirados pelo Laboratório. Se era o único membro ativo do Laboratório, a TI põe o e-mail de outra pessoa na lista de FR-006, e ela recebe o perfil ao entrar; suas ideias, votos e comentários permanecem.
- **Alguém tenta entrar com uma conta de fora do TRE-PI** (Gmail pessoal ou conta de outro órgão): o acesso é recusado, a tela explica que só a conta institucional é aceita e oferece entrar com outra conta. A recusa é registrada com data, hora e e-mail (FR-107), e nenhum usuário é criado.
- **Serviço de login trocado quando já há usuários cadastrados**: quem já tinha cadastro é recusado e orientado a procurar o Laboratório, sem criar um segundo usuário (FR-108). Ideias, votos e perfis permanecem no cadastro original. Por isso, a TI precisa migrar os usuários antes da troca.
- **Conta institucional recriada, ou e-mail que passou a outra pessoa**: a entrada é recusada (FR-108) até o Laboratório liberar o e-mail (FR-110). Depois, a pessoa entra como usuário novo, sem as ideias, os votos e os perfis do cadastro antigo.
- **Serviço de login fora do ar**: ninguém consegue entrar, mas quem já está com a sessão aberta continua usando o catálogo até o fim do prazo (FR-109).
- **Pessoa com conta institucional ativa pede a eliminação dos seus dados**: o cadastro é desativado junto, e ela não entra mais (FR-102). Se depois quiser voltar, o Laboratório a reativa, e os dados são registrados de novo no acesso seguinte; os perfis só voltam por nova concessão.
- **Conta de setor usada por várias pessoas**: é proibida (FR-001), mas o sistema não a reconhece sozinho. Quando for identificada, o Laboratório a desativa no admin, e ela perde o acesso no pedido seguinte (FR-009). Os votos e comentários já feitos permanecem, salvo se o Laboratório os corrigir no admin. O risco de uma conta dessas participar antes de ser identificada é aceito (Assumptions).
- **Pessoa sai do catálogo em um computador compartilhado**: ao confirmar a saída, a conta institucional também é encerrada, e quem usar o navegador em seguida precisa digitar a senha para entrar (FR-009).
- **Pessoa clica em "Sair" e desiste**: "Cancelar" volta à página anterior, e nenhuma sessão é encerrada. Se não houver página anterior, vai para o catálogo ou, sem sessão, para a página inicial. Um texto ainda não salvo não é mantido, como ao trocar de página.
- **Pessoa confirma a saída com a sessão do catálogo já expirada**: se a conta institucional ainda estiver aberta, o serviço de login pede a confirmação na tela dele, e a conta só é encerrada depois dela. Se já estiver encerrada, a pessoa volta direto à página inicial (FR-009).
- **Outra conta institucional foi aberta no mesmo navegador depois da entrada no catálogo**: ao sair, o serviço de login também pede a confirmação na tela dele (FR-009).
- **Serviço de login fora do ar no momento da saída**: a sessão do catálogo é encerrada, mas a pessoa vê o erro do navegador ou do serviço, e a conta institucional pode continuar aberta (FR-009).
- **Pessoa sai com o catálogo aberto em outra aba**: o próximo pedido dessa aba é recusado, com o aviso de fim de sessão (FR-009).
- **Laboratório revoga o perfil Gestão de alguém que está com o painel aberto**: a próxima ação no painel é negada.
- **Autor tenta acessar o rascunho de outra pessoa por link direto**: acesso negado, sem revelar se o rascunho existe.
- **Servidor ou gestor tenta descobrir a autoria pelos dados de uma ideia "Em avaliação" cujo autor ainda não foi revelado** (página, lista, busca, painel, e-mails, dados retornados ao navegador): nenhum desses canais contém a identidade do autor. Só o próprio autor e os membros do Laboratório a recebem.
- **Usuário sem o perfil Laboratório tenta abrir o admin**, mesmo sendo da Gestão ou da TI: acesso negado (FR-007).
- **Usuário com os perfis Laboratório e Gestão ao mesmo tempo**: vê o autor, pois o perfil Laboratório prevalece.
- **Pessoa altera o próprio e-mail no Keycloak**: no acesso seguinte, o cadastro passa a usar o novo e-mail (FR-102). Se ele for de fora dos domínios, a entrada é recusada (FR-001). Se já pertencer a outro usuário do Castanha, a entrada é recusada (FR-108). Se for um e-mail livre do TRE-PI que está na lista de FR-006, a pessoa ganharia o perfil Laboratório, e com ele o acesso ao admin, no primeiro acesso dela ou enquanto o Laboratório não tiver membro ativo. Esse risco é aceito (Assumptions). A troca fica registrada para o Laboratório (FR-102).
- **Prova de login com CPF e vínculo com o TRE**: o Castanha não guarda esses dados no cadastro nem os mostra em tela alguma. Eles deixam de existir no sistema quando a sessão termina (FR-111).

## Requirements *(mandatory)*

### Functional Requirements

**Acesso e perfis**

- **FR-001**: O sistema DEVE permitir acesso somente com a conta institucional do TRE-PI. Não há cadastro próprio de usuários nem senha local. Só contas pessoais podem ser usadas: contas de setor, compartilhadas por várias pessoas, são proibidas, e o Laboratório DEVE desativá-las no admin (FR-007) quando forem identificadas. Conta institucional é aquela cujo e-mail pertence a um dos domínios do TRE-PI definidos na configuração. O domínio DEVE ser comparado por inteiro: um subdomínio só é aceito se também estiver na lista. A verificação do e-mail pelo serviço de login não é exigida, porque as contas vêm do cadastro do próprio TRE-PI. Contas de fora DEVEM ser recusadas, com uma mensagem que explique o motivo e ofereça entrar com outra conta. A recusa é registrada conforme FR-107. Uma conta sem e-mail é tratada como falha de login (FR-109).
- **FR-002**: No primeiro acesso, o sistema DEVE registrar apenas os dados pessoais necessários: identificadores da conta institucional (incluindo o login), nome e e-mail institucional. O último acesso e outros dados da conta, como o CPF e o vínculo com o TRE, NÃO DEVEM ser guardados no cadastro (FR-111). De quem não é usuário, o único dado pessoal guardado pelo login é o registro de recusa de FR-107.
- **FR-003**: O sistema DEVE suportar três perfis: Servidor (todo usuário autenticado), Laboratório de Inovação e Gestão. Um usuário pode ter mais de um perfil.
- **FR-004**: Membros do Laboratório DEVEM poder conceder e revogar o perfil Gestão de qualquer servidor, dentro do sistema. Cada concessão e revogação DEVE ser registrada (quem, para quem, quando). Usuários desativados NÃO DEVEM aparecer na busca de servidores nem receber os perfis Gestão ou Laboratório. Os que já tinham um perfil aparecem na lista de membros com a indicação "desativado", para que possam ser removidos.
- **FR-005**: Membros do Laboratório DEVEM poder incluir e remover membros do Laboratório, por uma tela no sistema, inclusive a si mesmos. Cada inclusão e remoção DEVE ser registrada (quem, para quem, quando). O sistema NÃO DEVE permitir uma remoção que deixe o Laboratório sem nenhum membro ativo; usuários desativados não contam. A desativação e a eliminação de dados (FR-102) no admin não são impedidas, mas as ações de FR-102 e FR-110 DEVEM avisar quando atingirem o último membro ativo.
- **FR-006**: Os primeiros membros do Laboratório DEVEM ser definidos na instalação do sistema, por configuração, sem depender de tela. Eles são indicados pelo e-mail institucional e recebem o perfil no primeiro acesso. Enquanto o Laboratório não tiver nenhum membro ativo, a lista DEVE valer também para quem já tem cadastro ativo, que recebe o perfil ao entrar, com registro e sem responsável indicado. Ela NÃO DEVE reativar um cadastro desativado.
- **FR-007**: O sistema DEVE ter um admin, usado só para edições que as demais telas não permitem. DEVE ter acesso a ele todo usuário ativo com perfil Laboratório, autenticado com a conta institucional (FR-001), e ninguém mais: o perfil Gestão e o trabalho na TI não dão acesso. NÃO DEVE existir lista de autorizados na configuração. Os dados que identificam um usuário (identificadores, nome e e-mail) NÃO DEVEM ser editáveis no admin, salvo pelas ações de FR-102 e FR-110. O admin PODE mostrar todos os dados, inclusive rascunhos, o autor de ideias não reveladas e as notas individuais, como exceção a FR-035. Os dados de FR-111 são os únicos que ele NÃO DEVE mostrar. Cada alteração feita nele DEVE ser registrada (quem, o quê, quando). As demais proteções estão em FR-305 da [spec 003](../003-admin-prompt-ia/spec.md).

- **FR-008**: O sistema DEVE conferir os perfis e as autorizações atuais em cada pedido que recebe. "A partir da próxima ação" significa o primeiro pedido feito depois da mudança, inclusive em páginas já abertas. O que já está exibido na tela permanece até o próximo pedido, e um download já iniciado pode terminar.

- **FR-009**: Uma sessão DEVE durar no máximo 8 horas a partir da entrada, mesmo com uso contínuo, com prazo ajustável na configuração. Depois disso, é preciso entrar de novo com a conta institucional. Uma pessoa desativada pelo Laboratório no admin (FR-007) DEVE perder o acesso no pedido seguinte e não conseguir entrar de novo. Se a sessão terminar enquanto alguém escreve, a tela DEVE avisar e manter o texto digitado, para que possa ser enviado depois de entrar de novo. O fim do prazo encerra só a sessão do catálogo: o aviso dado na tela DEVE informar que a conta institucional pode continuar aberta no navegador e que, em computador compartilhado, é preciso usar "Sair" para encerrá-la. No admin, o fim do prazo leva direto ao serviço de login, sem esse aviso. Nos dois casos, se a conta institucional ainda estiver aberta, a nova entrada pode não pedir senha.
  - **Saída**: "Sair" DEVE levar a uma tela do catálogo que avise que sair encerra também a conta institucional e as sessões em outros sistemas, com as opções "Confirmar" e "Cancelar". Nenhuma sessão é encerrada antes da confirmação. "Cancelar" DEVE voltar à página anterior. Ao confirmar, o sistema DEVE encerrar a sessão do catálogo e a da conta institucional no serviço de login, sem outra confirmação, e levar à página inicial. A única exceção é quando o serviço de login não consegue ligar o pedido à conta aberta, como na sessão do catálogo já expirada: ele pode então pedir a confirmação na tela dele. O "Sair" do admin DEVE seguir o mesmo fluxo e levar à tela de saída pelo endereço público do sistema, mesmo quando o admin foi aberto por outro endereço.
  - **Página inicial**: o sistema DEVE ter uma página inicial pública, com o nome Castanha, que diga o que é o sistema, quem pode usá-lo (servidores do TRE-PI, com a conta institucional) e o que se faz nele (cadastrar, avaliar e comentar ideias), e tenha o botão "Entrar", que leva ao serviço de login. Ela NÃO DEVE mostrar ideias, números nem nomes de pessoas. Abri-la sem sessão NÃO DEVE iniciar o login. Quem chega a ela pela saída DEVE ver "Você saiu". Para quem já está com a sessão aberta, o botão leva ao catálogo, que tem endereço próprio e exige sessão.

**Cadastro de ideias e avaliação da IA**

- **FR-010**: O servidor DEVE poder cadastrar uma ideia informando título (obrigatório), descrição (obrigatória) e anexos (opcionais). Nenhum outro campo é pedido, além da opção de envio à IA, que já vem marcada (FR-015). O formulário e a área de anexos DEVEM mostrar um aviso fixo, sem exigir clique, para que o autor não inclua seu nome nem outros dados pessoais, seus ou de outras pessoas, no título, na descrição ou nos anexos.
- **FR-011**: Ao salvar, a ideia DEVE ser gravada imediatamente como Rascunho, independentemente da IA.
- **FR-012**: Anexos DEVEM ser aceitos apenas nos formatos PDF, imagem (JPEG, PNG e WebP) e vídeo (MP4, WebM e MOV), com o tipo verificado pelo conteúdo do arquivo e não pela extensão ou pelo tipo declarado. HTML, SVG e quaisquer outros formatos DEVEM ser recusados.
- **FR-013**: O sistema DEVE limitar o tamanho de cada anexo e a quantidade de anexos por ideia, informando os limites ao usuário antes e no momento do envio.
- **FR-014**: Anexos DEVEM ser entregues de forma que o navegador não execute seu conteúdo (o conteúdo nunca é servido como página ou script). O acesso a um anexo, inclusive por link direto, DEVE seguir a visibilidade atual da ideia: em rascunho, só o autor; ocultada, só o autor e o Laboratório; nos demais casos, todos os servidores.
- **FR-015**: O conteúdo de uma ideia só DEVE ser enviado à IA a pedido do autor, de duas formas: (a) no formulário de cadastro ou de edição, por uma caixa "Pedir avaliação da IA ao salvar", que vem marcada e pode ser desmarcada; (b) na página do rascunho, fora da edição, por um botão de enviar para a IA. A única exceção ao rascunho é a nova tentativa de FR-027. O pedido vale só para o conteúdo do momento em que foi feito: se o autor editar título, descrição ou anexos antes de a avaliação começar, o pedido DEVE ser cancelado, com aviso na tela, e nada é enviado até um novo pedido. A avaliação considera também os anexos enviados no mesmo salvamento. O autor NÃO DEVE precisar esperar o resultado para continuar usando o sistema.
- **FR-016**: A avaliação da IA DEVE conter uma nota de 0 a 5 para cada critério — custo, viabilidade técnica e execução (se a ideia pode ser feita em tempo hábil) — e sugestões textuais de melhoria da proposta.
- **FR-017**: A IA DEVE receber somente título, descrição e anexos da ideia. Nenhum dado do autor ou de outros servidores (nome, e-mail, lotação, votos, comentários) DEVE ser acrescentado pelo sistema ao que é enviado a ela. O que o próprio autor escrever no título, na descrição ou no conteúdo visível dos anexos é enviado como está; o aviso de FR-010 o orienta a não incluir dados pessoais.
- **FR-018**: O autor DEVE receber um e-mail quando a avaliação da IA da sua ideia ficar pronta.
- **FR-019**: Enquanto a ideia for Rascunho, o autor DEVE poder editar título, descrição e anexos, e pedir avaliação da IA (FR-015) sem limite de vezes, com no máximo uma avaliação em andamento por ideia.
- **FR-020**: Quando o conteúdo da ideia mudar depois da última avaliação, essa avaliação DEVE ser exibida como referente a uma versão anterior.
- **FR-021**: O autor DEVE poder excluir uma ideia em Rascunho. Ao excluir um rascunho ou um anexo, os arquivos correspondentes também DEVEM ser apagados do armazenamento; se essa remoção falhar, ela DEVE ser refeita automaticamente em até 48 horas.
- **FR-022**: O autor DEVE poder publicar o rascunho a qualquer momento, com ou sem avaliação da IA concluída, e mesmo com a IA indisponível. Ao publicar, a ideia passa a "Em avaliação" e registra a data de publicação.
- **FR-023**: Depois de publicada, a ideia NÃO DEVE poder ser editada nem excluída pelo autor.
- **FR-024**: A avaliação da IA NÃO DEVE bloquear a publicação, nem ocultar, rejeitar ou alterar a ordem de ideias em qualquer listagem.
- **FR-025**: As notas e sugestões da IA DEVEM ser visíveis apenas ao autor e ao Laboratório. A Gestão DEVE ver só as notas, no painel (FR-084), sem as sugestões. Nenhum outro servidor DEVE vê-las.
- **FR-026**: Toda exibição de notas ou sugestões da IA DEVE informar que foram geradas automaticamente e são apenas uma orientação.
- **FR-027**: Enquanto a IA estiver indisponível ou lenta, a avaliação DEVE continuar pendente, sem limite de tentativas, e ser concluída quando ela voltar. Se, porém, a IA estiver respondendo a outras ideias e exceder o tempo com a mesma ideia em 3 ciclos seguidos de tentativas (número ajustável na configuração), a avaliação DEVE passar a "falhou". Respostas inválidas e pedidos recusados pela IA DEVEM deixar a avaliação no estado "falhou", visível ao autor, com a opção de pedir nova tentativa, inclusive depois da publicação. Uma avaliação interrompida por falha do próprio sistema DEVE ser retomada automaticamente.
- **FR-028**: Antes de disponibilizar um anexo PDF ou de imagem a outros usuários, o sistema DEVE remover seus metadados (por exemplo, autor e programa do PDF, dados EXIF e localização de fotos). Em PDF, a remoção DEVE abranger as propriedades do documento, os metadados de páginas e de imagens internas, o nome do autor em anotações, os arquivos embutidos e as assinaturas digitais. Se o PDF tinha assinatura digital, o autor DEVE ser avisado no envio de que ela foi removida; um carimbo visível na página é conteúdo e permanece. Se a remoção não for possível (por exemplo, PDF protegido por senha ou arquivo corrompido), o envio DEVE ser recusado na hora, com mensagem que explique o motivo e como corrigir. Vídeos não são limpos; por isso, além do aviso de FR-010, ao anexar um vídeo o autor DEVE ser avisado de que os metadados do arquivo são mantidos e podem identificá-lo.
- **FR-029**: O nome original de um anexo DEVE ser visível apenas ao autor da ideia e aos membros do Laboratório. Para os demais usuários (inclusive a Gestão), em telas e downloads, o anexo DEVE aparecer com um nome gerado pelo sistema, sem relação com o nome original, mantendo só a extensão do tipo verificado.

**Avaliação pela comunidade**

- **FR-030**: Qualquer servidor DEVE poder avaliar uma ideia "Em avaliação" com um único clique, escolhendo de 1 a 5 estrelas, sem passo de confirmação, salvo as restrições de FR-031 e FR-036.
- **FR-031**: O autor NÃO DEVE poder avaliar a própria ideia.
- **FR-036**: Membros do Laboratório NÃO DEVEM votar nem mudar voto enquanto pertencerem ao Laboratório, inclusive se também tiverem o perfil Gestão. Votos dados antes de entrar no Laboratório são mantidos e continuam contando, mas não podem ser alterados. Quem sai do Laboratório só DEVE poder votar em ideias publicadas depois da sua saída mais recente; nas publicadas antes, continua sem votar nem mudar voto, mesmo que a votação seja reaberta.
- **FR-037**: *Retirado em 2026-12-30.* Bloqueava o voto de quem tinha acesso ao admin pela configuração. Hoje só o Laboratório tem esse acesso, e para ele vale FR-036.
- **FR-032**: Cada servidor DEVE ter no máximo um voto por ideia. Enquanto a ideia estiver "Em avaliação", ele DEVE poder mudar o voto; o novo valor substitui o anterior.
- **FR-033**: Nenhum voto novo ou alteração de voto DEVE ser aceito enquanto a avaliação da ideia estiver encerrada. Se o Laboratório reabrir a votação (FR-088), os votos anteriores são mantidos e os votos voltam a ser aceitos.
- **FR-034**: A média de estrelas (com uma casa decimal) e o número de votos de cada ideia publicada DEVEM ser visíveis a todos os servidores.
- **FR-035**: Os nomes de quem avaliou cada ideia DEVEM ser visíveis a todos os servidores. A nota individual de cada avaliador NÃO DEVE ser exibida a ninguém, nem ao Laboratório nem à Gestão; só a média e a contagem. A única exceção é o admin (FR-007), onde o Laboratório PODE ver e corrigir votos, com a média e a contagem recalculadas.

**Comentários**

- **FR-040**: Qualquer servidor DEVE poder comentar e responder a comentários em ideias com a discussão aberta (FR-045).
- **FR-041**: Comentários e respostas DEVEM exibir o nome de quem os escreveu e a data.
- **FR-042**: Comentários do autor da ideia NÃO DEVEM ter qualquer marcação, destaque ou diferença que indique a autoria da ideia.
- **FR-043**: O autor da ideia DEVE receber um e-mail a cada novo comentário ou resposta na sua ideia, exceto os escritos por ele mesmo.
- **FR-044**: Quem escreveu um comentário DEVE receber um e-mail a cada resposta a ele, exceto as escritas por ele mesmo.
- **FR-045**: A discussão DEVE ficar aberta nos status "Em avaliação", "Avaliação encerrada", "Levada à gestão" e "Priorizada". Nos status "Em execução", "Implantada" e "Arquivada", os comentários continuam visíveis, mas novos comentários e respostas NÃO DEVEM ser aceitos, e a tela DEVE informar que a discussão está encerrada.

**Catálogo**

- **FR-050**: O catálogo DEVE listar as ideias publicadas (todos os status exceto Rascunho), excluindo as ocultadas pela moderação. Só para membros do Laboratório, o catálogo DEVE oferecer a opção "Mostrar também as ocultadas", desmarcada por padrão, que as inclui no resultado com a indicação de que estão ocultadas, para que possam ser encontradas e restauradas (FR-075).
- **FR-051**: O catálogo DEVE oferecer busca por texto no título e na descrição, sem diferenciar maiúsculas, minúsculas e acentos.
- **FR-052**: O catálogo DEVE permitir ordenar por avaliação (maior média primeiro; empate desfeito pelo maior número de votos; ideias sem votos por último) e por data de publicação (mais recentes primeiro).
- **FR-053**: O catálogo DEVE permitir filtrar por status.
- **FR-054**: A página da ideia DEVE exibir título, descrição, anexos, status, data de publicação, média de estrelas, número de votos, nomes de quem avaliou e comentários.

**Anonimato do autor**

- **FR-060**: Enquanto a ideia estiver "Em avaliação" e o autor ainda não tiver sido revelado, a identidade do autor NÃO DEVE aparecer em nenhuma tela, notificação, resultado de busca ou dado entregue a qualquer usuário que não seja o próprio autor ou membro do Laboratório — incluindo usuários com perfil Gestão. O Laboratório vê o autor para apoiar a curadoria, nas telas e no admin (FR-007). Não há outra exceção. "Identidade do autor" abrange nome, e-mail, login, identificadores da conta institucional e do usuário no sistema, e nome original dos anexos, além de qualquer indicação de que uma pessoa é a autora.
- **FR-061**: O autor DEVE ser revelado na primeira vez em que a avaliação for encerrada (inclusive ao levar a ideia à gestão ou ao priorizá-la) e permanecer visível a partir daí, mesmo que a votação seja reaberta.
- **FR-063**: Quem vê o autor por uma das exceções de FR-060 NÃO DEVE divulgá-lo pelo sistema a outros usuários (por exemplo, em comentários ou justificativas). Enquanto o autor não tiver sido revelado, os campos de comentário e de justificativa DEVEM mostrar esse lembrete aos membros do Laboratório, sem exigir clique. Um comentário que revele o autor pode ser ocultado (FR-074).
- **FR-062**: Dentro do sistema, o autor DEVE conseguir ver a lista das próprias ideias, em qualquer status.

**Curadoria e moderação**

- **FR-070**: O Laboratório DEVE poder encerrar a avaliação de uma ideia "Em avaliação" a qualquer momento.
- **FR-071**: O Laboratório DEVE poder mudar o status das ideias apenas pelas transições do ciclo de vida: Em avaliação → Avaliação encerrada; Em avaliação → Levada à gestão (encerrando a avaliação no mesmo ato); Avaliação encerrada → Levada à gestão; Levada à gestão → Priorizada; Priorizada → Em execução; Em execução → Implantada; Avaliação encerrada ou Levada à gestão → Arquivada. Qualquer outra transição DEVE ser recusada (as transições da Gestão estão em FR-086 e a reversão, em FR-088). Enquanto uma ideia estiver ocultada, nenhuma mudança de status, inclusive priorização e reversão, DEVE ser aceita; é preciso restaurá-la antes (FR-075).
- **FR-072**: O sistema DEVE pedir confirmação antes de cada mudança de status.
- **FR-073**: Cada mudança de status DEVE ser registrada (status anterior, novo status, quem fez, quando) e DEVE gerar um e-mail ao autor da ideia, exceto quando ele mesmo fez a mudança. Quando a mudança for feita pela Gestão, os membros do Laboratório também DEVEM receber um e-mail, exceto quem fez a mudança.
- **FR-074**: O Laboratório DEVE poder ocultar uma ideia publicada ou um comentário, mediante justificativa obrigatória registrada. O autor do conteúdo DEVE receber um e-mail com a justificativa, exceto quando ele mesmo fez a ocultação.
- **FR-089**: Dados pessoais de terceiros ou dados sensíveis publicados em ideias, anexos ou comentários DEVEM ser tratados com a ocultação pelo Laboratório (FR-074), que os retira da vista dos demais servidores. Se for preciso eliminá-los, o Laboratório o faz pelo admin, editando os textos, inclusive as sugestões da IA que os repitam, e excluindo os anexos com seus arquivos (FR-021, FR-102). Ideias publicadas e comentários NÃO DEVEM ser excluídos por inteiro, nem no admin, para preservar os votos, as respostas e os registros de auditoria (FR-103).
- **FR-075**: O Laboratório DEVE poder restaurar um conteúdo ocultado; a restauração DEVE ser registrada.
- **FR-076**: Ocultar ou restaurar conteúdo DEVE ser sempre uma ação humana do Laboratório. A IA NÃO DEVE ocultar, sinalizar para ocultação automática nem remover conteúdo.
- **FR-077**: Conteúdo ocultado NÃO DEVE ser apagado; votos e comentários de uma ideia ocultada são preservados.
- **FR-078**: O Laboratório DEVE ver as notas e sugestões da IA das ideias publicadas.
- **FR-079**: Um membro do Laboratório PODE fazer a curadoria e a moderação de uma ideia da qual é autor (mudar status, desfazer mudanças, ocultar e restaurar conteúdo). O registro de cada uma dessas ações DEVE indicar que ela foi feita pelo próprio autor da ideia.

**Painel da Gestão**

- **FR-080**: O painel DEVE ser acessível apenas a usuários com perfil Gestão ou Laboratório.
- **FR-081**: O painel DEVE exibir o ranking das ideias publicadas e não ocultadas, com média de estrelas e número de votos, na mesma ordem da ordenação por avaliação do catálogo.
- **FR-082**: O painel DEVE exibir a quantidade de ideias publicadas por status.
- **FR-083**: O painel DEVE exibir, para um período escolhido pelo usuário (padrão: ano corrente), o número de ideias publicadas, votos, comentários e participantes distintos (servidores que publicaram, votaram ou comentaram no período).
- **FR-084**: O painel DEVE exibir, para cada ideia, as notas da IA (custo, viabilidade técnica e execução) lado a lado com a média da comunidade, com o aviso de FR-026, ou "sem avaliação da IA" quando não houver.
- **FR-085**: O painel DEVE respeitar o anonimato do autor (FR-060): enquanto o autor não tiver sido revelado, oculta-o de quem tem o perfil Gestão sem o perfil Laboratório, salvo nas ideias da própria pessoa, e o exibe para membros do Laboratório. Depois de revelado, o autor aparece para todos, mesmo com a votação reaberta (FR-061).
- **FR-086**: Usuários com perfil Gestão DEVEM poder marcar como Priorizada uma ideia em "Em avaliação", "Avaliação encerrada" ou "Levada à gestão", a partir do painel ou da página da ideia, com confirmação (FR-072). Se a ideia estiver "Em avaliação", a votação é encerrada no mesmo ato e o autor passa a ser revelado (FR-061). A Gestão PODE priorizar uma ideia da qual é autora; o registro DEVE indicar que a ação foi feita pelo próprio autor. A Gestão NÃO DEVE fazer nenhuma outra mudança de status.
- **FR-087**: O registro da mudança de status (FR-073) DEVE indicar se ela foi feita pelo Laboratório ou pela Gestão.
- **FR-088**: Somente o Laboratório DEVE poder desfazer a última mudança de status de uma ideia, voltando ao status imediatamente anterior, mediante justificativa obrigatória. Isso vale também para mudanças feitas pela Gestão. Desfazer uma mudança pode ser repetido, voltando um status de cada vez, mas nunca para "Rascunho". Ao voltar para "Em avaliação", a votação é reaberta e o autor continua revelado. A reversão é registrada como mudança de status (FR-073), com a justificativa, e gera e-mail ao autor.

**Notificações, idioma e acessibilidade**

- **FR-090**: Todas as notificações DEVEM ser enviadas por e-mail ao endereço institucional e conter link para a ideia. Usuários desativados NÃO DEVEM receber notificações de novos eventos.
- **FR-091**: A indisponibilidade do envio de e-mails NÃO DEVE impedir nenhuma ação do usuário; e-mails não enviados DEVEM ser reenviados depois.
- **FR-094**: O registro de cada e-mail, inclusive o texto, DEVE ser apagado automaticamente 90 dias após o envio ou, se ele nunca tiver sido entregue, 90 dias após a criação. O prazo DEVE ser ajustável na configuração.

**Privacidade e proteção de dados**

- **FR-100**: O sistema DEVE ter uma página de privacidade, acessível sem login e com link no rodapé de todas as telas, que informe: que a entrada usa o login único do TRE-PI (FR-108); quais dados são tratados e para quê; quem vê cada dado, incluindo que o nome de quem vota e de quem comenta é visível a todos, que a nota individual não é exibida nas telas e que o Laboratório pode ver o autor durante a votação e, no admin, ver e corrigir os votos, com as notas; que fica registrado quem criou, reativou ou excluiu uma versão do prompt da IA; por quanto tempo os dados são guardados; que a tentativa de entrar com uma conta de fora do TRE-PI é registrada com o e-mail usado (FR-107); que o serviço de login envia também o CPF, o vínculo com o TRE e outros dados do perfil, que o sistema não usa e guarda só enquanto a sessão estiver aberta (FR-111); que cada troca do próprio e-mail percebida no login é registrada só com a pessoa e a data e hora, para o Laboratório (FR-102); que o título, a descrição e os anexos que a IA consegue ler são enviados ao serviço de IA do TRE, que os repassa a um provedor externo, com a identificação desse provedor e o que ele faz com o conteúdo; que o sistema não revela o autor durante a votação, mas não impede que alguém o deduza por pistas como o estilo do texto; e o canal de contato de FR-102.
- **FR-101**: Sem exigir clique, a área de votação DEVE informar que o nome de quem vota é visível a todos, mas a nota não, e o formulário da ideia DEVE informar quem pode ver o autor e que ele é revelado a todos quando a votação termina. Junto à caixa e ao botão de envio à IA (FR-015), a tela DEVE informar que o conteúdo é enviado também a um provedor externo ao TRE.
- **FR-102**: Pedidos de acesso, correção ou eliminação de dados pessoais DEVEM ser atendidos pelo canal do encarregado de dados do TRE-PI, definido na configuração e indicado na página de privacidade. O Laboratório executa no admin (FR-007) o que for decidido. O canal atende também quem não é usuário, como a pessoa cuja tentativa de entrada foi recusada (FR-107). Nome e e-mail são corrigidos na conta institucional e atualizados no acesso seguinte. Cada troca de e-mail feita assim DEVE ser registrada só com a pessoa e a data e hora, sem o e-mail antigo nem o novo, visível somente ao Laboratório no admin (FR-007). A eliminação dos dados de um usuário DEVE:
  - trocar nome, login e e-mail por valores neutros, que não identifiquem a pessoa. O nome exibido passa a ser "Usuário removido", com um código;
  - desativar o cadastro, para que os dados não voltem num novo acesso. A pessoa DEVE ser informada disso antes da execução;
  - apagar os e-mails de notificação destinados a ela, enviados ou não. Os enviados a outras pessoas que citem o nome dela são apagados no prazo de FR-094;
  - apagar os rascunhos dela, com anexos e arquivos (FR-021);
  - retirar os perfis Laboratório e Gestão, com registro (FR-004, FR-005), mesmo que ela seja o último membro ativo do Laboratório;
  - manter ideias publicadas, votos, comentários e registros de auditoria, agora ligados aos valores neutros, e o identificador interno da conta no serviço de login, necessário para reconhecer e barrar o cadastro desativado.

  Antes de executar, a tela DEVE pedir confirmação e lembrar o Laboratório de que a pessoa precisa ter sido informada e de que, se o e-mail estiver na lista de FR-006, é preciso pedir antes à TI que o retire.

  Dados pessoais escritos em textos (ideias, comentários, justificativas, sugestões da IA) e anexos (FR-089), e os registros de recusa com o e-mail da pessoa, são tratados à parte pelo Laboratório no admin, conforme o que for decidido.
- **FR-103**: Ideias publicadas, votos, comentários e registros de auditoria (mudanças de status, moderação, perfis, alterações no admin e trocas de e-mail) DEVEM ser guardados enquanto o catálogo existir, sem exclusão automática, ressalvado o que for decidido em FR-102. Os registros de auditoria DEVEM indicar as pessoas só pela ligação com o cadastro, sem copiar nome, login ou e-mail; assim, a eliminação de FR-102 vale também para eles. O registro de uma alteração no admin NÃO DEVE guardar os valores anteriores nem os novos.
- **FR-104**: Registros técnicos (logs e mensagens de erro) NÃO DEVEM conter nome, e-mail, CPF, vínculo com o TRE, título, descrição, texto de comentários, conteúdo ou nome original de anexos. PODEM conter identificadores internos. Como esses identificadores permitem ligar uma pessoa a uma ideia, o acesso aos registros DEVE ser restrito à TI. O registro de recusas de FR-107 não é um registro técnico: fica nos dados do catálogo, e o e-mail recusado também NÃO DEVE aparecer nos logs.
- **FR-105**: A TI DEVE poder desligar o envio de conteúdo à IA pela configuração. Com a IA desligada, nada é enviado, inclusive de avaliações já pedidas, que ficam pendentes e são concluídas quando ela for religada; o restante do sistema funciona normalmente. Numa instalação nova, a IA DEVE vir desligada.
- **FR-106**: DEVE existir um procedimento de incidente documentado para os casos de autoria exposta antes da hora, de dados pessoais enviados indevidamente à IA e de dados de pessoas no prompt da IA. Ele DEVE definir como conter (ocultar a ideia ou o comentário, desligar a IA, desativar um acesso ou trocar e excluir a versão do prompt), o que registrar (o que houve, quando, dados e pessoas afetadas) e a quem comunicar (encarregado de dados do TRE-PI, Laboratório e pessoas afetadas), e indicar em cada passo se ele é do Laboratório ou da TI.
- **FR-107**: Cada recusa, feita pelo catálogo, de conta de fora dos domínios institucionais (FR-001) DEVE ser registrada só com data, hora e e-mail recusado, somente para investigação pelo Laboratório. Nenhum outro dado da pessoa ou do acesso é guardado. O registro DEVE ser visível somente ao Laboratório, no admin (FR-007), e NÃO DEVE criar um usuário. A mensagem de recusa DEVE informar que a tentativa foi registrada e ter link para a página de privacidade. Cada registro DEVE ser apagado automaticamente 90 dias após a tentativa, com prazo ajustável na configuração.
- **FR-108**: O serviço de login institucional DEVE ser o login único do TRE-PI (Keycloak, realm TRE-PI), o único aceito pelo catálogo. Não há outro serviço de login, nem a escolha de um na configuração. Se alguém entrar com uma conta cujo e-mail já pertence a um usuário cadastrado com outra identificação, o sistema DEVE recusar a entrada, orientar a pessoa a procurar o Laboratório de Inovação Cajuína LAB e NÃO DEVE criar um segundo usuário nem alterar o existente.
- **FR-109**: Se o login não puder ser concluído (serviço de login fora do ar, erro na comunicação com ele, conta sem e-mail), o sistema NÃO DEVE abrir a sessão e DEVE mostrar uma mensagem que oriente a tentar de novo ou procurar a TI, sem detalhes técnicos. Essas falhas não são registradas como recusa (FR-107). Se a conta tiver e-mail de fora dos domínios, vale a recusa de FR-001, com registro. Se a própria página do serviço de login não abrir, a pessoa vê o erro do navegador ou do serviço, fora do controle do catálogo. Sessões já abertas NÃO DEVEM ser afetadas.
- **FR-110**: Para atender quem foi recusado por FR-108, o Laboratório DEVE ter no admin uma ação que libere o e-mail de um cadastro. Ela DEVE trocar o e-mail e o login do cadastro antigo por valores neutros, desativá-lo, apagar os e-mails ainda não enviados a ele e ser registrada sem os valores anteriores. Nome, ideias (inclusive rascunhos), votos, comentários e perfis do cadastro antigo são mantidos, e os perfis ficam sem efeito. A pessoa recusada entra depois como usuário novo, e os perfis Laboratório e Gestão só voltam por nova concessão, salvo o Laboratório se o e-mail ainda estiver na lista de FR-006. Antes de confirmar, a tela DEVE lembrar o Laboratório de conferir a identidade da pessoa e, se o e-mail tiver passado a outra pessoa e estiver na lista de FR-006, de pedir antes à TI que o retire.
- **FR-111**: O serviço de login envia, na prova de login, dados além dos de FR-002, porque o cliente do Castanha segue a configuração padrão do realm TRE-PI: hoje, o CPF e o vínculo com o TRE da pessoa, e outros dados do perfil que estiverem preenchidos. A regra vale para qualquer dado além dos de FR-002, inclusive os que o realm passar a enviar no futuro. O sistema NÃO DEVE copiar esses dados para o cadastro, usá-los em alguma regra, exibi-los em tela alguma (inclusive o admin), enviá-los a outro serviço (inclusive a IA) nem registrá-los em logs (FR-104). A prova de login PODE ser guardada com a sessão, somente para encerrar a conta institucional na saída (FR-009). Ela DEVE deixar de existir quando a sessão terminar: na hora, ao sair; e em até 1 dia depois do vencimento do prazo de FR-009, quando a sessão expira. A desativação de uma pessoa (FR-009), a liberação do e-mail (FR-110) e a eliminação de dados (FR-102) DEVEM apagar na hora as sessões abertas dela. A decisão DEVE ficar registrada com o seu impacto na proteção de dados.
- **FR-092**: A interface DEVE estar em português do Brasil.
- **FR-093**: Todas as telas DEVEM seguir o eMAG (Modelo de Acessibilidade em Governo Eletrônico), incluindo a votação por estrelas, que DEVE ser operável por teclado e leitor de tela.

### Justificativa dos campos e passos (Princípio IV)

- **Título**: identifica a ideia no catálogo e na busca.
- **Descrição**: é o conteúdo que a comunidade avalia e que a IA analisa.
- **Anexos** (opcionais): permitem demonstrar a ideia ou um protótipo; não são exigidos para não criar atrito.
- **Opção de envio à IA** (caixa já marcada no formulário, botão fora da edição): o conteúdo vai a um provedor externo, então o autor precisa poder recusar. Quem quer a avaliação não dá nenhum clique a mais ao cadastrar.
- **Passo de publicação** separado do cadastro: dá ao autor a chance de melhorar a proposta com a orientação da IA antes de expô-la, já que a ideia publicada não pode ser editada.
- **Página inicial** antes do login: acrescenta um clique em "Entrar" para quem abre o endereço principal sem sessão. Sem ela, quem acabou de sair seria levado de volta ao login. Links diretos para as demais telas continuam indo direto ao login, sem esse clique.
- **Confirmação de saída**: sair encerra também a conta institucional e as sessões em outros sistemas, e a pessoa precisa saber disso antes. É um clique a mais, só para quem sai.
- **Opção "Mostrar também as ocultadas"** (só Laboratório): permite encontrar uma ideia ocultada para restaurá-la. Não afeta servidores comuns.
- **Confirmação de mudança de status** (só Laboratório e Gestão): evita erros de clique em ações que afetam a votação e o anonimato. Não afeta servidores comuns.
- **Justificativa de ocultação** (só Laboratório): exigida pela transparência da moderação.
- **Confirmação de "Eliminar dados pessoais" e de "Liberar e-mail"** (só Laboratório): as duas ações desativam um cadastro e apagam dados sem volta. Não afeta servidores comuns.

### Key Entities *(include if feature involves data)*

- **Usuário**: pessoa autenticada pela conta institucional. Atributos: identificadores institucionais (incluindo o login), nome, e-mail institucional, perfis (Laboratório, Gestão). Não inclui CPF nem vínculo com o TRE (FR-111).
- **Sessão**: acesso aberto de um usuário. Guarda a prova de login, com o CPF, o vínculo com o TRE e os outros dados que vêm nela, só para a saída (FR-009). É apagada ao sair, ao desativar a pessoa, ao liberar o e-mail dela, ao eliminar os dados dela ou em até 1 dia depois de vencer (FR-111).
- **Ideia**: proposta de inovação. Atributos: título, descrição, autor, status, data de criação, data de publicação, situação de moderação (visível/ocultada). Tem anexos, avaliações da IA, votos, comentários e histórico de status.
- **Anexo**: arquivo PDF, imagem ou vídeo ligado a uma ideia. Atributos: nome original (visível só ao autor e ao Laboratório), nome gerado para exibição aos demais, tipo verificado, tamanho, indicação de metadados removidos.
- **Avaliação da IA**: orientação automática sobre uma versão da ideia. Atributos: notas de custo, viabilidade técnica e execução (0 a 5), sugestões, situação (pendente, concluída, falhou), data, indicação de anexos não considerados, indicação de que se refere a uma versão anterior.
- **Voto**: avaliação de um servidor sobre uma ideia. Atributos: servidor, ideia, estrelas (1 a 5), data da última alteração. Um por servidor por ideia.
- **Comentário**: mensagem de um servidor numa ideia, opcionalmente em resposta a outro comentário. Atributos: autor, texto, data, comentário respondido, situação de moderação.
- **Mudança de status**: registro de cada transição. Atributos: ideia, status anterior, novo status, responsável, perfil do responsável (Laboratório ou Gestão), indicação de que o responsável é o autor da ideia, data, indicação de reversão e justificativa (obrigatória na reversão).
- **Ideia** (complemento): guarda também se o autor já foi revelado, para que a reabertura da votação não volte a ocultá-lo.
- **Ação de moderação**: registro de ocultação ou restauração. Atributos: conteúdo afetado (ideia ou comentário), ação, justificativa, responsável, indicação de que o responsável é o autor da ideia, data.
- **Concessão de perfil**: registro de concessão ou revogação dos perfis Gestão e Laboratório. Atributos: servidor afetado, perfil, ação, responsável, data.
- **Alteração no admin**: registro de cada alteração feita pelo Laboratório no admin. Atributos: responsável, dado alterado, descrição da alteração (sem os valores), data.
- **Troca de e-mail**: registro de cada vez que um usuário entra com um e-mail diferente do cadastrado. Atributos: usuário, data e hora. Não guarda os e-mails (FR-102). Guardado como os demais registros de auditoria (FR-103).
- **Recusa de acesso**: registro de cada tentativa de entrar com uma conta de fora dos domínios institucionais. Atributos: e-mail recusado, data e hora. O registro é apagado conforme FR-107.
- **Notificação**: e-mail a enviar. Atributos: destinatário, motivo, ideia relacionada, texto, situação, data de criação e data de envio. O registro é apagado conforme FR-094.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Um servidor que usa o sistema pela primeira vez consegue cadastrar e publicar uma ideia com título e descrição em menos de 3 minutos, sem ajuda.
- **SC-002**: Avaliar uma ideia exige exatamente um clique, e o resultado (média e contagem atualizadas) aparece para o servidor em até 1 segundo.
- **SC-003**: 100% dos cadastros e publicações são concluídos com sucesso mesmo com a IA indisponível.
- **SC-004**: Com a IA disponível, 95% das avaliações ficam prontas e notificadas ao autor em até 5 minutos após o pedido.
- **SC-005**: 95% das notificações por e-mail chegam ao destinatário em até 5 minutos após o evento.
- **SC-006**: Em testes que percorrem todas as telas, buscas, e-mails, anexos (nomes e metadados de PDF e imagem) e dados entregues a servidores e a usuários com perfil Gestão (sem perfil Laboratório), a identidade do autor de uma ideia "Em avaliação", quando ainda não revelado, não aparece em nenhum caso (zero vazamentos). Não contam como vazamento o que o próprio autor escreve no título, na descrição ou no conteúdo dos anexos (FR-010), os metadados de vídeo (FR-028) e o nome dele nos comentários que escreve, desde que sem indicação de autoria da ideia (FR-041, FR-042).
- **SC-007**: Em testes, nenhum dado de autor ou de outros servidores acrescentado pelo sistema é encontrado no que é enviado à IA (zero ocorrências). O que o próprio autor escreve na ideia ou nos anexos não conta (FR-017).
- **SC-008**: 100% dos arquivos fora dos formatos permitidos, inclusive disfarçados, são recusados.
- **SC-009**: Buscas e mudanças de ordenação ou filtro no catálogo mostram o resultado em até 2 segundos para um acervo de até 5.000 ideias.
- **SC-010**: As telas não apresentam erros nas verificações de acessibilidade do eMAG, e todas as jornadas podem ser concluídas só com teclado.
- **SC-011**: Nos 6 primeiros meses de uso, pelo menos 20% dos servidores do TRE-PI participam (publicam, votam ou comentam ao menos uma vez).
- **SC-012**: Em pesquisa com usuários após 3 meses, pelo menos 80% avaliam o cadastro e a votação como "fáceis" ou "muito fáceis".
- **SC-013**: Num conjunto de arquivos de teste com metadados em todos os locais listados em FR-028, 100% dos PDFs e imagens aceitos ficam sem nenhum desses metadados, e 100% dos que não podem ser limpos são recusados.
- **SC-014**: Em testes com todos os formatos aceitos, 100% dos anexos abertos por link direto são baixados, sem serem exibidos como página nem executarem conteúdo, e 100% dos acessos sem permissão são recusados.

## Assumptions

- **Anonimato e o Laboratório**: durante a avaliação, o Laboratório vê o autor; a Gestão não. Essa exceção está prevista no Princípio III da constituição (versão 2.0.0).
- **Limites de anexos**: valores iniciais de até 5 anexos por ideia, até 20 MB por PDF ou imagem e até 200 MB por vídeo, ajustáveis na configuração.
- **Limites de texto**: título com até 150 caracteres e descrição com até 10.000 caracteres.
- **Avaliação da IA exibida**: vale a mais recente. Versões anteriores não precisam ser exibidas.
- **Priorização pela Gestão**: a Gestão só pode marcar ideias como Priorizada. Arquivar, colocar em execução e marcar como implantada continuam com o Laboratório, que acompanha a execução.
- **Autor não retira ideia publicada**: para retirar uma ideia publicada, o autor pede ao Laboratório, que pode ocultá-la.
- **Notificações sem preferências**: no MVP, todos os e-mails descritos são enviados; não há tela para desativá-los.
- **Ranking sem número mínimo de votos**: a média é sempre exibida com a contagem de votos, sem corte mínimo.
- **Dados de servidores desligados**: ideias, votos e comentários permanecem com o nome registrado (FR-103).
- **Norma de retenção**: ainda não foi identificada uma norma do TRE-PI aplicável. Os prazos de FR-094, FR-103 e FR-107 valem até que ela seja indicada.
- **Acesso à infraestrutura**: o acesso direto ao banco de dados, ao armazenamento de arquivos e às cópias de segurança não passa pelo sistema. Ele é restrito à TI e segue os controles do TRE-PI. Dados apagados no sistema podem permanecer nas cópias de segurança até elas expirarem.
- **Dedução do autor**: pistas combinadas, como o estilo do texto, a participação nos comentários ou a ausência na lista de avaliadores, podem levar alguém a supor quem é o autor. O risco é aceito no MVP: o sistema garante que não entrega a autoria nem indícios diretos (FR-060), não que ela seja impossível de supor.
- **Serviço de IA**: o serviço interno do TRE repassa o conteúdo a um provedor externo. O conteúdo não leva dados do autor acrescentados pelo sistema (FR-017), mas leva tudo o que ele escreveu.
- **Condições para a implantação**: antes do uso em produção, DEVEM estar registrados: (1) para ligar a IA, a confirmação da equipe responsável sobre qual é o provedor externo, em que país trata os dados, por quanto tempo guarda o conteúdo e se o usa para treinamento, com a avaliação do encarregado de dados; (2) o aceite da TI do TRE-PI quanto à ausência de antivírus; (3) o canal do encarregado de dados (FR-102); (4) o cliente do catálogo cadastrado no realm TRE-PI do Keycloak (FR-108); (5) o aceite da TI do TRE-PI quanto às contas de setor ainda não identificadas; (6) a entrega, em produção, dos arquivos estáticos do admin e do editor do prompt, na forma definida no deploy (sem eles, o prompt ainda pode ser editado num campo simples, mas sem a formatação visível). Depois que houver usuários reais, uma eventual troca do serviço de login exige nova decisão e a migração dos usuários antes, sob responsabilidade da TI do TRE-PI (FR-108).
- **E-mail alterável no Keycloak**: no realm TRE-PI, a pessoa pode alterar o próprio e-mail, e o Castanha não pede mudança disso à TI. Como a lista de FR-006 é feita de e-mails, alguém poderia trocar o seu por um e-mail livre do TRE-PI que esteja nela e receber o perfil Laboratório, no primeiro acesso ou enquanto não houver membro ativo. Com o perfil, usaria o admin e veria autores e notas. O risco é aceito, pois exige um e-mail do domínio ainda sem dono no Keycloak. Permanecem as proteções: o Keycloak proíbe e-mails repetidos, e o Castanha recusa e-mail que já pertence a outro usuário (FR-108) e registra cada troca de e-mail (FR-102) e cada concessão de perfil. A TI deve manter a lista só com e-mails em uso. Esse aceite substitui a antiga condição de implantação que exigia confirmar que ninguém altera o próprio e-mail.
- **Padrão do Keycloak do TRE-PI**: o Castanha segue a configuração padrão dos demais clientes do realm, com os escopos padrão. O nome de usuário costuma ser igual à parte local do e-mail, mas o sistema não depende disso, porque pode haver exceções.
- **Contas de setor**: o sistema não as reconhece sozinho. Até ser identificada, uma conta dessas pode votar e comentar, e seus votos e comentários permanecem depois da desativação, salvo correção pelo Laboratório no admin. O risco é aceito no MVP.
- **E-mail liberado e voto repetido**: depois de FR-110, quem teve a conta recriada é um usuário novo. Ele poderia votar em ideias que já avaliou, que cadastrou ou que acompanhou como membro do Laboratório. O risco é aceito por ser um caso raro, e o Laboratório pode corrigir os votos no admin.
- **Dependências**: conta institucional no login único do TRE-PI (Keycloak, FR-108), serviço interno de IA do TRE e serviço de envio de e-mail institucional.

### Fora do escopo deste MVP

- Cadastro por voz (o servidor fala a ideia, o sistema transcreve e preenche título e descrição). Desejado para uma versão futura.
- Verificação de anexos por antivírus. Desejada para uma versão futura; depende de informações ainda não disponíveis (por exemplo, se o TRE-PI já tem um serviço de verificação que possa ser integrado). No MVP, a proteção vem da verificação de tipo pelo conteúdo (FR-012) e da entrega segura (FR-014). Risco residual: um PDF, imagem ou vídeo válido pode conter código malicioso que explore uma falha do programa usado para abri-lo depois de baixado. A TI do TRE-PI é a responsável por aceitar esse risco, com registro antes da implantação.
- Campanhas ou ciclos de avaliação com prazo.
- Integração com sistemas de gestão de projetos para acompanhar a execução.
- Edição de ideias publicadas e preferências de notificação.
- Migração dos usuários cadastrados ao trocar o serviço de login. Antes do uso em produção, a troca é livre, porque não há usuários reais; depois, exige uma migração feita pela TI do TRE-PI antes da troca.
