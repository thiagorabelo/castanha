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

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Cadastrar uma ideia e receber orientação da IA (Priority: P1)

O servidor cadastra uma ideia com título, descrição e, se quiser, anexos (PDF, imagens ou vídeo) que demonstrem a ideia ou um protótipo. A ideia é salva como rascunho imediatamente. Em seguida, a IA avalia a ideia sem bloquear o servidor: atribui notas de 0 a 5 em custo, viabilidade técnica e execução, e sugere como melhorar a proposta. O autor recebe um e-mail quando a avaliação fica pronta. Enquanto a ideia é rascunho, o autor pode editá-la e pedir nova avaliação quantas vezes quiser. Quando estiver satisfeito, publica a ideia, que entra em avaliação pela comunidade e não pode mais ser editada.

**Why this priority**: sem ideias cadastradas e publicadas não há catálogo. É a jornada que gera todo o conteúdo do sistema e entrega valor ao autor (orientação para melhorar a proposta) mesmo antes de existir comunidade ativa.

**Independent Test**: um servidor entra, cadastra uma ideia com um anexo, recebe o e-mail de avaliação pronta, vê as notas e sugestões, edita a ideia, pede nova avaliação e publica. Pode ser testado sozinho: a ideia publicada aparece como "Em avaliação".

**Acceptance Scenarios**:

1. **Given** um servidor autenticado, **When** ele informa título e descrição e salva, **Then** a ideia é gravada como Rascunho na hora, visível só para ele, e a avaliação da IA é solicitada sem que ele precise esperar.
2. **Given** uma ideia em Rascunho com avaliação da IA solicitada, **When** a IA conclui a avaliação, **Then** o autor recebe um e-mail avisando, e a página da ideia mostra as três notas (0 a 5) e as sugestões, com aviso de que foram geradas automaticamente e são apenas uma orientação.
3. **Given** uma ideia em Rascunho, **When** o autor edita título, descrição ou anexos, **Then** as alterações são salvas e a avaliação anterior da IA aparece marcada como referente a uma versão anterior da ideia.
4. **Given** uma ideia em Rascunho, **When** o autor pede nova avaliação da IA, **Then** uma nova avaliação é feita sobre o conteúdo atual e substitui a anterior na tela.
5. **Given** a IA indisponível ou lenta, **When** o servidor cadastra e publica uma ideia, **Then** o cadastro e a publicação funcionam normalmente; a avaliação da IA fica pendente e é concluída quando a IA voltar.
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
4. **Given** uma ideia "Em avaliação", **When** qualquer e-mail de notificação é enviado a alguém que não é o autor, **Then** o e-mail não identifica o autor da ideia.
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
5. **Given** qualquer listagem ou busca, **When** o resultado é exibido, **Then** rascunhos e ideias ocultadas pela moderação nunca aparecem, e ideias "Em avaliação" não mostram o autor.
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
5. **Given** uma ideia "Em avaliação" no ranking, **When** o painel é exibido a um usuário com perfil Gestão que não é do Laboratório, **Then** o autor não aparece.
6. **Given** um servidor sem o perfil Gestão nem o perfil Laboratório, **When** ele tenta acessar o painel, **Then** o acesso é negado.
7. **Given** uma ideia "Em avaliação", "Avaliação encerrada" ou "Levada à gestão", **When** um usuário com perfil Gestão a marca como Priorizada e confirma, **Then** a ideia passa a "Priorizada", a votação é encerrada se ainda estava aberta, o autor passa a ser exibido, o autor recebe um e-mail e o Laboratório é avisado por e-mail de que a Gestão priorizou a ideia.
8. **Given** uma ideia em "Priorizada", "Em execução", "Implantada" ou "Arquivada", **When** um usuário com perfil Gestão tenta priorizá-la, **Then** a ação não está disponível.
9. **Given** um usuário com perfil Gestão, **When** ele tenta qualquer outra mudança de status, **Then** a mudança é recusada.

---

### Edge Cases

- **IA indisponível, lenta ou com resposta inválida**: a ideia continua salva e publicável; a avaliação fica "pendente" ou "falhou" e o autor pode pedir nova tentativa. Uma resposta fora do formato esperado (por exemplo, nota fora de 0 a 5) é descartada e tratada como falha.
- **Publicação antes de a IA terminar**: a publicação é permitida; a avaliação em andamento é concluída e associada à ideia publicada, e o autor recebe o e-mail normalmente.
- **Pedidos repetidos de avaliação**: enquanto houver uma avaliação em andamento para a ideia, um novo pedido não cria outra; o autor vê que a avaliação está em andamento.
- **Edição durante uma avaliação em andamento**: o resultado é exibido marcado como referente a uma versão anterior da ideia.
- **Anexo que a IA não consegue interpretar** (por exemplo, vídeo): a avaliação é feita com o que a IA consegue ler, e o resultado informa quais anexos não foram considerados.
- **Arquivo disfarçado** (conteúdo HTML ou executável com extensão de imagem ou PDF): recusado, pois o tipo é verificado pelo conteúdo do arquivo.
- **PDF ou imagem cujos metadados não podem ser removidos** (por exemplo, PDF com senha ou arquivo corrompido): o envio é recusado com mensagem que explica o motivo e como corrigir; nada é gravado (FR-028).
- **Anexo acima do limite de tamanho ou de quantidade**: recusado com mensagem que informa o limite.
- **Anexo com o nome do autor no nome do arquivo** (por exemplo, "proposta_joao_silva.pdf"): os demais usuários veem só um nome gerado pelo sistema (FR-029).
- **Anexo com o nome do autor nos metadados** (PDF ou imagem): os metadados são removidos antes de o arquivo ser exibido a outros. Os metadados de vídeos não são removidos, e o autor é avisado disso no envio (FR-028).
- **Autor escreve algo que o identifica** no título, na descrição ou no conteúdo visível de um anexo: o sistema não detecta nem impede; a responsabilidade é do autor, orientado pelo aviso fixo do formulário e dos anexos (FR-010).
- **Comentário enviado depois que a ideia passou a "Em execução" com a página aberta**: o comentário é recusado e a tela informa que a discussão foi encerrada.
- **Voto em ideia cuja avaliação foi encerrada enquanto a página estava aberta**: o voto é recusado e a tela é atualizada com a situação final.
- **Ex-membro do Laboratório abre uma ideia publicada antes da sua saída**: a opção de votar não está disponível, a tela informa o motivo e nenhuma tentativa de voto é aceita (FR-036).
- **Pessoa da TI com acesso ao painel de emergência abre uma ideia em votação**: a opção de votar não está disponível, a tela informa o motivo e nenhuma tentativa de voto é aceita (FR-037).
- **Ideia com poucos votos no topo do ranking**: a contagem de votos é sempre exibida ao lado da média, para que o leitor pondere.
- **Ideia sem votos**: exibe "sem avaliações" em vez de média zero e fica no fim da ordenação por avaliação.
- **Comentário ocultado com respostas**: as respostas permanecem; o lugar do comentário mostra "comentário ocultado pela moderação".
- **Ideia ocultada**: votos e comentários são preservados; nada é apagado. Se restaurada, volta com tudo.
- **Servidor desligado ou sem acesso à conta institucional**: deixa de entrar no sistema; suas ideias, votos e comentários permanecem.
- **Laboratório revoga o perfil Gestão de alguém que está com o painel aberto**: a próxima ação no painel é negada.
- **Autor tenta acessar o rascunho de outra pessoa por link direto**: acesso negado, sem revelar se o rascunho existe.
- **Servidor ou gestor tenta descobrir a autoria pelos dados de uma ideia "Em avaliação"** (página, lista, busca, painel, e-mails, dados retornados ao navegador): nenhum desses canais contém a identidade do autor. Só o próprio autor e os membros do Laboratório a recebem, além da TI no painel de emergência (FR-007).
- **Usuário sem autorização da TI tenta abrir o painel de emergência**, mesmo sendo do Laboratório ou da Gestão: acesso negado.
- **Usuário com os perfis Laboratório e Gestão ao mesmo tempo**: vê o autor, pois o perfil Laboratório prevalece.

## Requirements *(mandatory)*

### Functional Requirements

**Acesso e perfis**

- **FR-001**: O sistema DEVE permitir acesso somente com a conta institucional do TRE-PI. Não há cadastro próprio de usuários nem senha local.
- **FR-002**: No primeiro acesso, o sistema DEVE registrar apenas os dados pessoais necessários: identificador da conta institucional, nome e e-mail institucional.
- **FR-003**: O sistema DEVE suportar três perfis: Servidor (todo usuário autenticado), Laboratório de Inovação e Gestão. Um usuário pode ter mais de um perfil.
- **FR-004**: Membros do Laboratório DEVEM poder conceder e revogar o perfil Gestão de qualquer servidor, dentro do sistema. Cada concessão e revogação DEVE ser registrada (quem, para quem, quando).
- **FR-005**: Membros do Laboratório DEVEM poder incluir e remover membros do Laboratório, por uma tela no sistema, inclusive a si mesmos. Cada inclusão e remoção DEVE ser registrada (quem, para quem, quando). O sistema NÃO DEVE permitir remover o último membro do Laboratório.
- **FR-006**: Os primeiros membros do Laboratório DEVEM ser definidos na instalação do sistema, por configuração, sem depender de tela.
- **FR-007**: O sistema DEVE ter um painel de emergência para modificações nos dados não previstas nas demais telas. O acesso DEVE ser restrito a pessoas da TI definidas por configuração, autenticadas com a conta institucional (FR-001); os perfis Laboratório e Gestão não dão acesso a ele. O painel PODE mostrar todos os dados, inclusive o autor de ideias não reveladas e as notas individuais, como exceção a FR-025, FR-029, FR-035 e FR-060. Cada alteração feita nele DEVE ser registrada (quem, o quê, quando).

**Cadastro de ideias e avaliação da IA**

- **FR-010**: O servidor DEVE poder cadastrar uma ideia informando título (obrigatório), descrição (obrigatória) e anexos (opcionais). Nenhum outro campo é pedido. O formulário e a área de anexos DEVEM mostrar um aviso fixo, sem exigir clique, para que o autor não inclua seu nome nem outros dados pessoais no título, na descrição ou nos anexos.
- **FR-011**: Ao salvar, a ideia DEVE ser gravada imediatamente como Rascunho, independentemente da IA.
- **FR-012**: Anexos DEVEM ser aceitos apenas nos formatos PDF, imagem e vídeo, com o tipo verificado pelo conteúdo do arquivo e não pela extensão ou pelo tipo declarado. HTML e quaisquer outros formatos DEVEM ser recusados.
- **FR-013**: O sistema DEVE limitar o tamanho de cada anexo e a quantidade de anexos por ideia, informando os limites ao usuário antes e no momento do envio.
- **FR-014**: Anexos DEVEM ser entregues de forma que o navegador não execute seu conteúdo (o conteúdo nunca é servido como página ou script).
- **FR-015**: Após salvar um rascunho, o sistema DEVE solicitar a avaliação da IA sem que o servidor precise esperar o resultado para continuar usando o sistema.
- **FR-016**: A avaliação da IA DEVE conter uma nota de 0 a 5 para cada critério — custo, viabilidade técnica e execução (se a ideia pode ser feita em tempo hábil) — e sugestões textuais de melhoria da proposta.
- **FR-017**: A IA DEVE receber somente título, descrição e anexos da ideia. Nenhum dado do autor ou de outros servidores (nome, e-mail, lotação, votos, comentários) DEVE ser acrescentado pelo sistema ao que é enviado a ela. O que o próprio autor escrever no título, na descrição ou no conteúdo visível dos anexos é enviado como está; o aviso de FR-010 o orienta a não incluir dados pessoais.
- **FR-018**: O autor DEVE receber um e-mail quando a avaliação da IA da sua ideia ficar pronta.
- **FR-019**: Enquanto a ideia for Rascunho, o autor DEVE poder editar título, descrição e anexos, e pedir nova avaliação da IA sem limite de vezes, com no máximo uma avaliação em andamento por ideia.
- **FR-020**: Quando o conteúdo da ideia mudar depois da última avaliação, essa avaliação DEVE ser exibida como referente a uma versão anterior.
- **FR-021**: O autor DEVE poder excluir uma ideia em Rascunho.
- **FR-022**: O autor DEVE poder publicar o rascunho a qualquer momento, com ou sem avaliação da IA concluída, e mesmo com a IA indisponível. Ao publicar, a ideia passa a "Em avaliação" e registra a data de publicação.
- **FR-023**: Depois de publicada, a ideia NÃO DEVE poder ser editada nem excluída pelo autor.
- **FR-024**: A avaliação da IA NÃO DEVE bloquear a publicação, nem ocultar, rejeitar ou alterar a ordem de ideias em qualquer listagem.
- **FR-025**: As notas e sugestões da IA DEVEM ser visíveis apenas ao autor, ao Laboratório e à Gestão (no painel). Nenhum outro servidor DEVE vê-las.
- **FR-026**: Toda exibição de notas ou sugestões da IA DEVE informar que foram geradas automaticamente e são apenas uma orientação.
- **FR-027**: Falhas ou respostas inválidas da IA DEVEM deixar a avaliação no estado "falhou", visível ao autor, com a opção de pedir nova tentativa.
- **FR-028**: Antes de disponibilizar um anexo PDF ou de imagem a outros usuários, o sistema DEVE remover seus metadados (por exemplo, autor e programa do PDF, dados EXIF e localização de fotos). Se a remoção não for possível (por exemplo, PDF protegido por senha ou arquivo corrompido), o envio DEVE ser recusado na hora, com mensagem que explique o motivo e como corrigir. Vídeos não são limpos; por isso, além do aviso de FR-010, ao anexar um vídeo o autor DEVE ser avisado de que os metadados do arquivo são mantidos e podem identificá-lo.
- **FR-029**: O nome original de um anexo DEVE ser visível apenas ao autor da ideia e aos membros do Laboratório. Para os demais usuários (inclusive a Gestão), em telas e downloads, o anexo DEVE aparecer com um nome gerado pelo sistema, sem relação com o nome original, mantendo só a extensão do tipo verificado.

**Avaliação pela comunidade**

- **FR-030**: Qualquer servidor DEVE poder avaliar uma ideia "Em avaliação" com um único clique, escolhendo de 1 a 5 estrelas, sem passo de confirmação, salvo as restrições de FR-031, FR-036 e FR-037.
- **FR-031**: O autor NÃO DEVE poder avaliar a própria ideia.
- **FR-036**: Membros do Laboratório NÃO DEVEM votar nem mudar voto enquanto pertencerem ao Laboratório, inclusive se também tiverem o perfil Gestão. Votos dados antes de entrar no Laboratório são mantidos e continuam contando, mas não podem ser alterados. Quem sai do Laboratório só DEVE poder votar em ideias publicadas depois da sua saída mais recente; nas publicadas antes, continua sem votar nem mudar voto, mesmo que a votação seja reaberta.
- **FR-037**: Quem tem acesso ao painel de emergência (FR-007) NÃO DEVE votar nem mudar voto enquanto tiver esse acesso, porque pode ver o autor. Votos dados antes são mantidos e continuam contando, mas não podem ser alterados.
- **FR-032**: Cada servidor DEVE ter no máximo um voto por ideia. Enquanto a ideia estiver "Em avaliação", ele DEVE poder mudar o voto; o novo valor substitui o anterior.
- **FR-033**: Nenhum voto novo ou alteração de voto DEVE ser aceito enquanto a avaliação da ideia estiver encerrada. Se o Laboratório reabrir a votação (FR-088), os votos anteriores são mantidos e os votos voltam a ser aceitos.
- **FR-034**: A média de estrelas (com uma casa decimal) e o número de votos de cada ideia publicada DEVEM ser visíveis a todos os servidores.
- **FR-035**: Os nomes de quem avaliou cada ideia DEVEM ser visíveis a todos os servidores. A nota individual de cada avaliador NÃO DEVE ser exibida a ninguém, nem ao Laboratório nem à Gestão; só a média e a contagem. A única exceção é o painel de emergência (FR-007).

**Comentários**

- **FR-040**: Qualquer servidor DEVE poder comentar e responder a comentários em ideias com a discussão aberta (FR-045).
- **FR-041**: Comentários e respostas DEVEM exibir o nome de quem os escreveu e a data.
- **FR-042**: Comentários do autor da ideia NÃO DEVEM ter qualquer marcação, destaque ou diferença que indique a autoria da ideia.
- **FR-043**: O autor da ideia DEVE receber um e-mail a cada novo comentário ou resposta na sua ideia, exceto os escritos por ele mesmo.
- **FR-044**: Quem escreveu um comentário DEVE receber um e-mail a cada resposta a ele, exceto as escritas por ele mesmo.
- **FR-045**: A discussão DEVE ficar aberta nos status "Em avaliação", "Avaliação encerrada", "Levada à gestão" e "Priorizada". Nos status "Em execução", "Implantada" e "Arquivada", os comentários continuam visíveis, mas novos comentários e respostas NÃO DEVEM ser aceitos, e a tela DEVE informar que a discussão está encerrada.

**Catálogo**

- **FR-050**: O catálogo DEVE listar as ideias publicadas (todos os status exceto Rascunho), excluindo as ocultadas pela moderação.
- **FR-051**: O catálogo DEVE oferecer busca por texto no título e na descrição, sem diferenciar maiúsculas, minúsculas e acentos.
- **FR-052**: O catálogo DEVE permitir ordenar por avaliação (maior média primeiro; empate desfeito pelo maior número de votos; ideias sem votos por último) e por data de publicação (mais recentes primeiro).
- **FR-053**: O catálogo DEVE permitir filtrar por status.
- **FR-054**: A página da ideia DEVE exibir título, descrição, anexos, status, data de publicação, média de estrelas, número de votos, nomes de quem avaliou e comentários.

**Anonimato do autor**

- **FR-060**: Enquanto a ideia estiver "Em avaliação" e o autor ainda não tiver sido revelado, a identidade do autor NÃO DEVE aparecer em nenhuma tela, notificação, resultado de busca ou dado entregue a qualquer usuário que não seja o próprio autor ou membro do Laboratório — incluindo usuários com perfil Gestão. O Laboratório vê o autor para apoiar a curadoria. A única outra exceção é o painel de emergência da TI (FR-007).
- **FR-061**: O autor DEVE ser revelado na primeira vez em que a avaliação for encerrada (inclusive ao levar a ideia à gestão ou ao priorizá-la) e permanecer visível a partir daí, mesmo que a votação seja reaberta.
- **FR-062**: Dentro do sistema, o autor DEVE conseguir ver a lista das próprias ideias, em qualquer status.

**Curadoria e moderação**

- **FR-070**: O Laboratório DEVE poder encerrar a avaliação de uma ideia "Em avaliação" a qualquer momento.
- **FR-071**: O Laboratório DEVE poder mudar o status das ideias apenas pelas transições do ciclo de vida: Em avaliação → Avaliação encerrada; Em avaliação → Levada à gestão (encerrando a avaliação no mesmo ato); Avaliação encerrada → Levada à gestão; Levada à gestão → Priorizada; Priorizada → Em execução; Em execução → Implantada; Avaliação encerrada ou Levada à gestão → Arquivada. Qualquer outra transição DEVE ser recusada (as transições da Gestão estão em FR-086 e a reversão, em FR-088).
- **FR-072**: O sistema DEVE pedir confirmação antes de cada mudança de status.
- **FR-073**: Cada mudança de status DEVE ser registrada (status anterior, novo status, quem fez, quando) e DEVE gerar um e-mail ao autor da ideia. Quando a mudança for feita pela Gestão, os membros do Laboratório também DEVEM receber um e-mail.
- **FR-074**: O Laboratório DEVE poder ocultar uma ideia publicada ou um comentário, mediante justificativa obrigatória registrada. O autor do conteúdo DEVE receber um e-mail com a justificativa.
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
- **FR-085**: O painel DEVE respeitar o anonimato do autor (FR-060): oculta o autor de ideias "Em avaliação" para quem tem só o perfil Gestão e o exibe para membros do Laboratório.
- **FR-086**: Usuários com perfil Gestão DEVEM poder marcar como Priorizada uma ideia em "Em avaliação", "Avaliação encerrada" ou "Levada à gestão", a partir do painel ou da página da ideia, com confirmação (FR-072). Se a ideia estiver "Em avaliação", a votação é encerrada no mesmo ato e o autor passa a ser revelado (FR-061). A Gestão NÃO DEVE fazer nenhuma outra mudança de status.
- **FR-087**: O registro da mudança de status (FR-073) DEVE indicar se ela foi feita pelo Laboratório ou pela Gestão.
- **FR-088**: Somente o Laboratório DEVE poder desfazer a última mudança de status de uma ideia, voltando ao status imediatamente anterior, mediante justificativa obrigatória. Isso vale também para mudanças feitas pela Gestão. Desfazer uma mudança pode ser repetido, voltando um status de cada vez, mas nunca para "Rascunho". Ao voltar para "Em avaliação", a votação é reaberta e o autor continua revelado. A reversão é registrada como mudança de status (FR-073), com a justificativa, e gera e-mail ao autor.

**Notificações, idioma e acessibilidade**

- **FR-090**: Todas as notificações DEVEM ser enviadas por e-mail ao endereço institucional e conter link para a ideia.
- **FR-091**: A indisponibilidade do envio de e-mails NÃO DEVE impedir nenhuma ação do usuário; e-mails não enviados DEVEM ser reenviados depois.
- **FR-094**: O registro de cada e-mail enviado, inclusive o texto, DEVE ser apagado automaticamente 90 dias após o envio. O prazo DEVE ser ajustável na configuração.
- **FR-092**: A interface DEVE estar em português do Brasil.
- **FR-093**: Todas as telas DEVEM seguir o eMAG (Modelo de Acessibilidade em Governo Eletrônico), incluindo a votação por estrelas, que DEVE ser operável por teclado e leitor de tela.

### Justificativa dos campos e passos (Princípio IV)

- **Título**: identifica a ideia no catálogo e na busca.
- **Descrição**: é o conteúdo que a comunidade avalia e que a IA analisa.
- **Anexos** (opcionais): permitem demonstrar a ideia ou um protótipo; não são exigidos para não criar atrito.
- **Passo de publicação** separado do cadastro: dá ao autor a chance de melhorar a proposta com a orientação da IA antes de expô-la, já que a ideia publicada não pode ser editada.
- **Confirmação de mudança de status** (só Laboratório e Gestão): evita erros de clique em ações que afetam a votação e o anonimato. Não afeta servidores comuns.
- **Justificativa de ocultação** (só Laboratório): exigida pela transparência da moderação.

### Key Entities *(include if feature involves data)*

- **Usuário**: pessoa autenticada pela conta institucional. Atributos: identificador institucional, nome, e-mail institucional, perfis (Laboratório, Gestão).
- **Ideia**: proposta de inovação. Atributos: título, descrição, autor, status, data de criação, data de publicação, situação de moderação (visível/ocultada). Tem anexos, avaliações da IA, votos, comentários e histórico de status.
- **Anexo**: arquivo PDF, imagem ou vídeo ligado a uma ideia. Atributos: nome original (visível só ao autor e ao Laboratório), nome gerado para exibição aos demais, tipo verificado, tamanho, indicação de metadados removidos.
- **Avaliação da IA**: orientação automática sobre uma versão da ideia. Atributos: notas de custo, viabilidade técnica e execução (0 a 5), sugestões, situação (pendente, concluída, falhou), data, indicação de anexos não considerados, indicação de que se refere a uma versão anterior.
- **Voto**: avaliação de um servidor sobre uma ideia. Atributos: servidor, ideia, estrelas (1 a 5), data da última alteração. Um por servidor por ideia.
- **Comentário**: mensagem de um servidor numa ideia, opcionalmente em resposta a outro comentário. Atributos: autor, texto, data, comentário respondido, situação de moderação.
- **Mudança de status**: registro de cada transição. Atributos: ideia, status anterior, novo status, responsável, perfil do responsável (Laboratório ou Gestão), indicação de que o responsável é o autor da ideia, data, indicação de reversão e justificativa (obrigatória na reversão).
- **Ideia** (complemento): guarda também se o autor já foi revelado, para que a reabertura da votação não volte a ocultá-lo.
- **Ação de moderação**: registro de ocultação ou restauração. Atributos: conteúdo afetado (ideia ou comentário), ação, justificativa, responsável, indicação de que o responsável é o autor da ideia, data.
- **Concessão de perfil**: registro de concessão ou revogação dos perfis Gestão e Laboratório. Atributos: servidor afetado, perfil, ação, responsável, data.
- **Alteração no painel de emergência**: registro de cada alteração feita pela TI. Atributos: responsável, dado alterado, descrição da alteração, data.
- **Notificação**: e-mail a enviar. Atributos: destinatário, motivo, ideia relacionada, texto, situação e data de envio. O registro é apagado 90 dias após o envio (FR-094).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Um servidor que usa o sistema pela primeira vez consegue cadastrar e publicar uma ideia com título e descrição em menos de 3 minutos, sem ajuda.
- **SC-002**: Avaliar uma ideia exige exatamente um clique, e o resultado (média e contagem atualizadas) aparece para o servidor em até 1 segundo.
- **SC-003**: 100% dos cadastros e publicações são concluídos com sucesso mesmo com a IA indisponível.
- **SC-004**: Com a IA disponível, 95% das avaliações ficam prontas e notificadas ao autor em até 5 minutos após o pedido.
- **SC-005**: 95% das notificações por e-mail chegam ao destinatário em até 5 minutos após o evento.
- **SC-006**: Em testes que percorrem todas as telas, buscas, e-mails, anexos (nomes e metadados de PDF e imagem) e dados entregues a servidores e a usuários com perfil Gestão (sem perfil Laboratório), a identidade do autor de uma ideia "Em avaliação" não aparece em nenhum caso (zero vazamentos). Não contam como vazamento o que o próprio autor escreve no título, na descrição ou no conteúdo dos anexos (FR-010), os metadados de vídeo (FR-028) e o nome dele nos comentários que escreve, desde que sem indicação de autoria da ideia (FR-041, FR-042).
- **SC-007**: Em testes, nenhum dado de autor ou de outros servidores acrescentado pelo sistema é encontrado no que é enviado à IA (zero ocorrências). O que o próprio autor escreve na ideia ou nos anexos não conta (FR-017).
- **SC-008**: 100% dos arquivos fora dos formatos permitidos, inclusive disfarçados, são recusados.
- **SC-009**: Buscas e mudanças de ordenação ou filtro no catálogo mostram o resultado em até 2 segundos para um acervo de até 5.000 ideias.
- **SC-010**: As telas não apresentam erros nas verificações de acessibilidade do eMAG, e todas as jornadas podem ser concluídas só com teclado.
- **SC-011**: Nos 6 primeiros meses de uso, pelo menos 20% dos servidores do TRE-PI participam (publicam, votam ou comentam ao menos uma vez).
- **SC-012**: Em pesquisa com usuários após 3 meses, pelo menos 80% avaliam o cadastro e a votação como "fáceis" ou "muito fáceis".

## Assumptions

- **Anonimato e o Laboratório**: durante a avaliação, o Laboratório vê o autor; a Gestão não. Essa exceção está prevista no Princípio III da constituição (versão 1.2.0).
- **Limites de anexos**: valores iniciais de até 5 anexos por ideia, até 20 MB por PDF ou imagem e até 200 MB por vídeo, ajustáveis na configuração.
- **Limites de texto**: título com até 150 caracteres e descrição com até 10.000 caracteres.
- **Avaliação da IA exibida**: vale a mais recente. Versões anteriores não precisam ser exibidas.
- **Priorização pela Gestão**: a Gestão só pode marcar ideias como Priorizada. Arquivar, colocar em execução e marcar como implantada continuam com o Laboratório, que acompanha a execução.
- **Autor não retira ideia publicada**: para retirar uma ideia publicada, o autor pede ao Laboratório, que pode ocultá-la.
- **Notificações sem preferências**: no MVP, todos os e-mails descritos são enviados; não há tela para desativá-los.
- **Ranking sem número mínimo de votos**: a média é sempre exibida com a contagem de votos, sem corte mínimo.
- **Dados de servidores desligados**: ideias, votos e comentários permanecem com o nome registrado; a política de retenção segue as normas do TRE-PI.
- **Dependências**: conta institucional (login único do TRE-PI), serviço interno de IA do TRE e serviço de envio de e-mail institucional.

### Fora do escopo deste MVP

- Cadastro por voz (o servidor fala a ideia, o sistema transcreve e preenche título e descrição). Desejado para uma versão futura.
- Verificação de anexos por antivírus. Desejada para uma versão futura; depende de informações ainda não disponíveis (por exemplo, se o TRE-PI já tem um serviço de verificação que possa ser integrado). No MVP, a proteção vem da verificação de tipo pelo conteúdo (FR-012) e da entrega segura (FR-014).
- Campanhas ou ciclos de avaliação com prazo.
- Integração com sistemas de gestão de projetos para acompanhar a execução.
- Edição de ideias publicadas e preferências de notificação.
