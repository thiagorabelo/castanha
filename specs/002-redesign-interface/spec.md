# Feature Specification: Redesign da Interface do Castanha

**Feature Branch**: `002-redesign-interface`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Redesign da interface do Castanha, conforme o 'Modelo G: Caju com Pomar', já aprovado. Todas as telas, no computador e no celular. Só muda a interface: regras de negócio, permissões, anonimato e API da spec 001 continuam iguais. Topo consistente em todas as telas. No celular, o menu vira um botão 'Menu'. Manter o eMAG e o uso completo só com o teclado. Comparar o modelo com a aplicação atual e listar toda diferença de comportamento ou de texto, para decisão."

## Contexto

O Castanha funciona, mas a sua interface é provisória. O Modelo G dá a ele uma identidade própria:
verde-escuro, laranja-caju e a castanha como símbolo. Esta funcionalidade leva essa identidade a
todas as telas, sem mudar o que o sistema faz.

**Documentos desta pasta**

- [modelo/modelo-g-caju-pomar.html](modelo/modelo-g-caju-pomar.html): a referência visual aprovada.
  Abre direto no navegador. O link "Todos os modelos" não funciona nesta cópia.
- [diferencas.md](diferencas.md): as 94 diferenças de comportamento ou de texto entre o modelo e a
  aplicação, numeradas de D-01 a D-94, cada uma com uma recomendação.

**O que vale quando os documentos discordam**, nesta ordem:

1. A constituição e a [spec 001](../001-catalogo-ideias-mvp/spec.md), nas regras de negócio,
   permissões, anonimato e API.
2. As decisões registradas em [diferencas.md](diferencas.md) e, onde não houver decisão, a
   recomendação.
3. Esta spec.
4. O modelo.

Os requisitos desta spec começam em FR-201 e SC-201, para não se confundirem com os da spec 001,
que são citados no código.

## Clarifications

### Session 2026-12-26

- Q: Ao clicar no quadrado de um PDF, ele deve abrir numa nova aba do navegador, mesmo que hoje o sistema só permita baixá-lo? → A: Não. O PDF tem só "Baixar" e o quadrado não é clicável, para manter as regras da spec 001.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Navegar com o mesmo topo em todas as telas (Priority: P1)

A pessoa abre qualquer tela, no computador ou no celular, e encontra o mesmo cabeçalho e a mesma
faixa de título. Ela sempre sabe em que sistema está, em que tela está e como voltar.

**Why this priority**: o topo aparece em todas as telas, e as outras histórias são construídas
sobre ele. Sozinho, já dá ao sistema a nova identidade.

**Independent Test**: percorrer todas as telas em largura de computador e de celular, com cada
perfil, e comparar cabeçalho, faixa de título e rodapé.

**Acceptance Scenarios**:

1. **Given** uma pessoa que entrou, **When** ela passa por todas as telas, exceto o Início, **Then** o cabeçalho e a faixa de título têm a mesma posição, altura mínima e aparência, sem deslocamento ao trocar de tela.
2. **Given** uma pessoa na página de uma ideia publicada, **When** ela olha o topo, **Then** vê o caminho "Início / Catálogo / Ideia" e o item "Catálogo" marcado no menu.
3. **Given** um servidor sem outro perfil, **When** ele abre o menu, **Then** vê só "Catálogo" e "Minhas ideias".
4. **Given** uma pessoa que entrou, num celular, **When** ela aciona o botão "Menu", **Then** aparecem os itens do seu perfil, o seu nome e "Sair".
5. **Given** o menu do celular aberto por teclado, **When** a pessoa tecla Esc, **Then** o menu fecha e o foco volta ao botão "Menu".
6. **Given** um visitante que não entrou, num celular, **When** ele abre o Início, a Privacidade ou o acesso recusado, **Then** vê "Entrar" no topo, sem o botão "Menu".

---

### User Story 2 - Encontrar, ler e avaliar ideias (Priority: P1)

O servidor chega pelo Início, entra, percorre o catálogo em cartões, abre uma ideia, lê, dá a sua
nota e comenta.

**Why this priority**: é o uso mais comum e o que gera a participação que o sistema busca.

**Independent Test**: com um servidor, ir do Início até o voto e o comentário, no computador e no
celular, e conferir que a regra de cada passo é a mesma de antes.

**Acceptance Scenarios**:

1. **Given** o catálogo com ideias publicadas, **When** o servidor o abre, **Then** cada ideia aparece num cartão com status, título, nota, votos e data de publicação.
2. **Given** uma ideia sem votos, **When** ela aparece no catálogo, **Then** o cartão mostra "Sem avaliações" no lugar da nota.
3. **Given** uma ideia "Em avaliação" cujo autor não foi revelado, **When** um servidor ou a Gestão vê o cartão ou a página, **Then** o nome do autor não aparece em nenhum lugar, nem em texto só para leitor de tela.
4. **Given** uma ideia em que o servidor pode votar, **When** ele escolhe uma estrela, **Then** o voto é registrado com um clique, sem confirmação.
5. **Given** a página de uma ideia no computador, **When** ela abre, **Then** a avaliação da comunidade está na lateral, no alto; no celular, está logo depois da descrição.
6. **Given** uma ideia com uma imagem anexada, **When** a pessoa aciona o quadrado da imagem, **Then** a imagem inteira abre numa janela, sem ser baixada, e "Baixar" continua disponível na linha e na janela.
7. **Given** mais de 20 ideias no catálogo, **When** o servidor chega ao fim da lista, **Then** pode ir para a próxima página.

---

### User Story 3 - Cadastrar uma ideia e cuidar dos rascunhos (Priority: P2)

O servidor escreve a ideia com os avisos importantes à vista, salva o rascunho, revê, publica e
acompanha as suas ideias.

**Why this priority**: sem ideias novas o catálogo para, mas o cadastro atual já funciona enquanto
a nova aparência não chega.

**Independent Test**: com um servidor, cadastrar uma ideia com anexo, continuar editando,
publicar e localizá-la em "Minhas ideias".

**Acceptance Scenarios**:

1. **Given** o formulário de cadastro, **When** ele abre, **Then** os avisos sobre dados pessoais, sobre quem vê o autor e sobre salvar não publicar estão visíveis sem nenhum clique.
2. **Given** o formulário de cadastro, **When** ele abre, **Then** a opção de pedir a avaliação da IA está no estado definido pela spec 001 (marcada).
3. **Given** um rascunho, **When** o autor aciona "Publicar", **Then** a confirmação aparece na janela do próprio sistema, igual às demais confirmações.
4. **Given** um servidor com rascunhos e ideias publicadas, **When** ele abre "Minhas ideias", **Then** os rascunhos vêm primeiro, numa seção própria, e as publicadas depois, em cartões.
5. **Given** um servidor sem nenhuma ideia, **When** ele abre "Minhas ideias", **Then** vê "Você ainda não cadastrou nenhuma ideia." e o botão de cadastrar.
6. **Given** o formulário com texto ou arquivo não salvo, **When** o servidor aciona "Cancelar", **Then** o sistema pede confirmação; se ele desistir de sair, tudo o que escreveu continua no formulário.
7. **Given** o formulário sem nada a salvar, **When** o servidor aciona "Cancelar", **Then** volta a "Minhas ideias" sem confirmação.
8. **Given** uma ideia arquivada, **When** ela aparece em "Minhas ideias", **Then** mostra o status "Arquivada", sem a barra de etapas.

---

### User Story 4 - Trabalhar na curadoria, no painel e nos perfis (Priority: P3)

O Laboratório faz a curadoria e administra os perfis. A Gestão acompanha os números, consulta o
ranking e prioriza ideias. Tudo com a nova aparência.

**Why this priority**: são telas de poucas pessoas, que já conhecem o sistema.

**Independent Test**: com uma pessoa do Laboratório e outra da Gestão, repetir todas as ações
dessas telas e comparar o resultado com o anterior.

**Acceptance Scenarios**:

1. **Given** uma pessoa do Laboratório na página de uma ideia, **When** ela abre a Curadoria, **Then** vê só as ações permitidas para aquele status, com os mesmos nomes de hoje.
2. **Given** uma pessoa só do Laboratório, **When** ela abre o painel, **Then** não vê o botão "Priorizar".
3. **Given** o painel aberto por alguém da Gestão, **When** essa pessoa vê uma ideia cujo autor não foi revelado, **Then** lê "Autor não revelado".
4. **Given** o painel, **When** as notas da IA aparecem, **Then** a tela informa que foram geradas automaticamente e são apenas uma orientação.
5. **Given** a tela de perfis num celular, **When** o Laboratório busca uma pessoa, **Then** consegue incluí-la ou removê-la sem rolar a tela para os lados.

---

### User Story 5 - Usar tudo por teclado e leitor de tela (Priority: P1)

A pessoa que não usa mouse, usa leitor de tela ou amplia a tela conclui qualquer tarefa.

**Why this priority**: é obrigação legal e princípio da constituição. Vale para cada história
anterior, e não como etapa final.

**Independent Test**: refazer as jornadas das histórias 1 a 4 só com o teclado, com leitor de tela
e com ampliação de 200%.

**Acceptance Scenarios**:

1. **Given** qualquer tela, **When** a pessoa tecla Tab pela primeira vez, **Then** recebe o atalho "Pular para o conteúdo".
2. **Given** qualquer tela, inclusive no celular, **When** a pessoa avança com Tab, **Then** o foco segue a ordem em que os elementos aparecem e está sempre visível, no fundo claro e no escuro.
3. **Given** uma pessoa que não distingue cores, **When** ela olha as estrelas, o status ou o item atual do menu, **Then** entende o estado por forma ou texto, sem depender da cor.
4. **Given** uma janela de confirmação ou de anexo aberta, **When** a pessoa usa o teclado, **Then** o foco fica dentro dela, Esc cancela e, ao fechar, o foco volta a quem a abriu.

### Edge Cases

- **Título muito longo**: um título de 150 caracteres, mesmo sem espaços, quebra de linha na faixa, no cartão e no ranking, sem ser cortado nem sair da tela.
- **Nome de pessoa longo**: o cabeçalho não sobrepõe itens; se faltar espaço, quebra de linha.
- **Um só voto**: aparece "1 voto", no singular.
- **Listas longas**: páginas do catálogo e do ranking e avisos "Mostrando N de M" continuam existindo, embora o modelo não os mostre.
- **Só rascunhos ou só publicadas**: aparece apenas a seção que tem ideias.
- **Status que pula etapas**: uma ideia que vai de "Em avaliação" direto a "Priorizada" mostra "Etapa 4 de 6".
- **Vídeo anexado**: o quadrado mostra o tipo do arquivo, sem miniatura, e abre a janela com o vídeo, que não começa a tocar sozinho.
- **PDF anexado**: o quadrado mostra o tipo do arquivo, não recebe foco nem abre nada; o PDF é obtido por "Baixar".
- **Vídeo em formato que o navegador não toca** (comum em MOV): a janela avisa e oferece "Baixar".
- **Sessão expirada ou sistema fora do ar**: os avisos atuais aparecem com o visual novo, e o que a pessoa escreveu não se perde.
- **Fonte ou imagem que não carrega**: os textos continuam legíveis e nenhuma informação se perde.
- **Menu do celular aberto ao girar o aparelho**: a navegação se ajusta à nova largura, sem ficar duplicada nem inacessível.

## Requirements *(mandatory)*

### Functional Requirements

**Alcance e limites**

- **FR-201**: A nova aparência DEVE ser aplicada a todas as telas: Início, Catálogo, Ideia (como servidor, autor, Laboratório e Gestão), Rascunho, Cadastrar ideia, Editar rascunho, Minhas ideias, Painel da Gestão, Perfis, Privacidade, Sair, Acesso recusado (nos seus quatro motivos), Página restrita e Página não encontrada. Também DEVE ser aplicada às janelas de confirmação e aos avisos de sessão terminada, sistema fora do ar, espera e erro.
- **FR-202**: As regras de negócio, as permissões, o anonimato e a API da spec 001 NÃO DEVEM mudar. O que cada pessoa pode ver e fazer continua igual.
- **FR-203**: Cores, letras, formas, espaços e disposição DEVEM seguir o modelo, ressalvado o que a acessibilidade exigir (FR-219 a FR-226).
- **FR-204**: Os quadros "Só neste modelo", a barra preta do topo e os dados, nomes e notas do modelo NÃO DEVEM existir no produto.
- **FR-205**: Cada diferença de [diferencas.md](diferencas.md) DEVE ser resolvida pela decisão registrada nela ou, na falta de decisão, pela recomendação. Uma diferença de comportamento ou de texto encontrada depois DEVE ser acrescentada à lista antes de ser implementada.
- **FR-206**: Carregar as telas NÃO DEVE enviar pedidos a serviços de fora do Castanha, nem para buscar letras ou imagens. O modelo busca a letra na internet; o produto DEVE trazê-la consigo.

**Topo e rodapé**

- **FR-207**: Todas as telas DEVEM ter o mesmo cabeçalho, com o logotipo que leva ao Início, a navegação do perfil, o nome da pessoa e "Sair". Para quem não entrou, DEVE haver o logotipo e "Entrar" (D-01, D-07).
- **FR-208**: Todas as telas, exceto o Início, DEVEM ter a mesma faixa de título, com o caminho de navegação, o título da tela e, quando houver, a ação principal. O Início DEVE ter, no lugar dela, a abertura do modelo (D-02, D-06).
- **FR-209**: O menu DEVE marcar a seção em que a pessoa está, inclusive na página de uma ideia, no rascunho e no cadastro, visualmente e para leitor de tela (D-03, D-04).
- **FR-210**: Em telas de até 760 pixels de largura, a navegação DEVE ficar recolhida num botão com o texto "Menu". Ao ser acionado, ele DEVE mostrar os itens, o nome da pessoa e "Sair". O botão DEVE informar ao leitor de tela se o menu está aberto. O menu DEVE fechar ao escolher um item, ao acionar o botão de novo e com Esc (D-05).
- **FR-211**: Todas as telas DEVEM ter o mesmo rodapé, com o link para a Privacidade. Em telas com pouco conteúdo, ele DEVE ficar no fim da janela.

**Telas**

- **FR-212**: O Catálogo DEVE mostrar as ideias em cartões e manter a busca, o filtro, a ordenação, as páginas, a opção do Laboratório de incluir as ocultadas e o endereço que reproduz a consulta. A busca DEVE acontecer só ao acionar o botão "Buscar" ou teclar Enter, e não a cada letra (D-13).
- **FR-213**: A página da ideia DEVE reunir a avaliação da comunidade num quadro próprio e mostrar os demais blocos na ordem do modelo (D-21). Cada bloco restrito DEVE dizer quem o vê (D-63).
- **FR-214**: Os anexos DEVEM aparecer em linhas com tipo, nome, tamanho e o botão "Baixar". Acionar o quadrado de uma imagem ou de um vídeo DEVE abrir uma janela, sobre a página, com o conteúdo inteiro e as ações "Baixar" e "Fechar". Se o navegador não conseguir exibir o conteúdo, a janela DEVE dizer isso e manter "Baixar". O quadrado de um PDF só indica o tipo e NÃO DEVE ser acionável: o PDF tem só "Baixar", em linha com a entrega segura da spec 001 (FR-014 e SC-014 daquela spec) (D-28, D-29).
- **FR-215**: O formulário de cadastro e de edição DEVE pedir os mesmos campos de hoje, com os avisos fixos visíveis sem clique e um contador de caracteres no título e na descrição (D-41, D-58). O botão "Cancelar" DEVE voltar a "Minhas ideias". Se houver título, descrição ou arquivo ainda não salvo, ele DEVE pedir confirmação antes de descartá-los; sem nada a perder, DEVE sair direto (D-59).
- **FR-216**: "Minhas ideias" DEVE separar rascunhos e publicadas e mostrar, em cada publicada, a nota, os votos e a etapa do ciclo de vida (D-45, D-67, D-68).
- **FR-217**: O Painel da Gestão DEVE mostrar os números do período, as ideias por status em barras e o ranking em lista numerada. Todo valor mostrado em barra ou estrela DEVE aparecer também em número (D-47, D-48).
- **FR-218**: Todas as confirmações DEVEM usar a mesma janela do sistema, inclusive as de publicar e excluir rascunho (D-38).

**Acessibilidade e celular**

- **FR-219**: Todas as telas DEVEM seguir o eMAG, e todas as ações DEVEM poder ser feitas só com o teclado.
- **FR-220**: A ordem de leitura e de foco DEVE ser a mesma ordem visual, no computador e no celular. Há uma única exceção, confirmada pelo responsável em 2026-12-26: na página da ideia, no computador, o leitor de tela lê a descrição antes do quadro lateral que está à esquerda dela (votação ou "Próximo passo"). A ordem do foco continua igual à visual (D-21; [research.md](research.md), R206).
- **FR-221**: O foco DEVE ser visível em todos os elementos acionáveis, sobre fundo claro e escuro, com contraste mínimo de 3 para 1 em relação ao fundo.
- **FR-222**: Textos DEVEM ter contraste mínimo de 4,5 para 1 (3 para 1 em textos grandes). Bordas de campos e símbolos que transmitem informação DEVEM ter no mínimo 3 para 1. Onde uma cor do modelo não atender, ela DEVE ser ajustada ao tom mais próximo que atenda.
- **FR-223**: Nenhuma informação DEVE depender só da cor. Estrelas escolhidas e não escolhidas DEVEM ter formas diferentes (D-26).
- **FR-224**: As telas DEVEM funcionar a partir de 320 pixels de largura e com ampliação de 200%, sem perda de conteúdo e sem rolagem horizontal da página.
- **FR-225**: Botões, campos e itens de menu DEVEM ter área de toque de pelo menos 44 por 44 pixels no celular. Links no meio de um texto não entram nessa regra.
- **FR-226**: O atalho "Pular para o conteúdo", os avisos para leitor de tela e a devolução do foco depois de cada ação DEVEM continuar funcionando como hoje (D-71).

**O que não pode se perder**

- **FR-227**: Todo aviso, mensagem de erro, estado de espera ou lista vazia que existe hoje DEVE continuar existindo, mesmo que o modelo não o mostre (D-71 a D-87).
- **FR-228**: A nova interface NÃO DEVE mostrar o nome do autor de uma ideia, nem o nome de quem escreveu um comentário ocultado, a quem não o vê hoje. Isso inclui textos só para leitor de tela, títulos de página e textos alternativos (D-35).

### Passos a mais para o usuário

A constituição (Princípio IV) pede que cada passo extra seja justificado.

- **Abrir o "Menu" no celular**: um toque a mais, em troca de ver o conteúdo sem rolar a tela.
- **Abrir "Quem avaliou"** (D-24): um clique a mais para uma informação secundária, que pode ter até 100 nomes.
- **Abrir uma imagem anexada** (D-28): um clique a mais, em troca de uma página mais curta. Decisão do responsável pelo produto.
- **Nenhum campo novo** é pedido. Votar continua exigindo um único clique.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-201**: 100% das telas de FR-201 têm a nova aparência, em larguras de 320, 768 e 1280 pixels.
- **SC-202**: Em 100% das telas, exceto o Início, o cabeçalho e o começo da faixa de título ficam na mesma posição, sem deslocamento perceptível ao trocar de tela.
- **SC-203**: As verificações automáticas de acessibilidade não apontam nenhum erro em nenhuma tela, nas larguras de computador e de celular, inclusive com o menu, as janelas de confirmação e a janela de anexo abertos.
- **SC-204**: 100% das jornadas das histórias 1 a 4 são concluídas só com o teclado, no computador e na largura de celular.
- **SC-205**: 100% das verificações de permissão e de anonimato da spec 001 continuam passando, sem alteração, e a API não muda.
- **SC-206**: Nenhuma tela apresenta rolagem horizontal da página a partir de 320 pixels de largura.
- **SC-207**: Nenhuma tela faz pedido a serviços de fora do Castanha.
- **SC-208**: As 94 diferenças listadas têm resultado verificado: cada uma aparece no produto conforme a decisão ou a recomendação.
- **SC-209**: Os limites de tempo e de cliques da spec 001 (SC-001, SC-002 e SC-009 daquela spec) continuam atendidos.
- **SC-210**: O responsável pelo produto compara cada tela com o modelo e aprova todas antes da entrega.

## Assumptions

- **Admin e e-mails ficam de fora.** O admin do Laboratório, em `/admin/`, não é uma tela do modelo, e os e-mails não são telas. Este redesign não muda nenhum dos dois; as mudanças do admin estão na [spec 003](../003-admin-prompt-ia/spec.md).
- **"Celular" é a largura de até 760 pixels**, a mesma em que o modelo muda de disposição. O modelo não desenha o botão "Menu"; o comportamento de FR-210 é uma proposta desta spec.
- **Só há tema claro**, como no modelo.
- **O modelo não é código do produto.** Ele serve de referência visual; os textos valem conforme a lista de diferenças.
- **A área tracejada dos anexos é só visual.** Arrastar arquivos para ela não é uma função nova prometida aqui.
- **A imagem da castanha e a letra do modelo podem ser usadas e distribuídas com o produto.** A licença da letra deve ser conferida no plano.
- **A lista "Minhas ideias" continua limitada às 100 mais recentes**, somando rascunhos e publicadas, porque a API não muda.
- **Dependência**: a spec 001 está implementada e é a referência das regras. Se uma decisão contrariar aquela spec (por exemplo, D-39, sobre a caixa da IA), ela precisa ser alterada antes.
