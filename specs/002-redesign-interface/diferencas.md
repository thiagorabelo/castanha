# Diferenças entre o Modelo G e a aplicação atual

**Criado em**: 2026-12-25 | **Spec**: [spec.md](spec.md) | **Modelo**: [modelo-g-caju-pomar.html](modelo/modelo-g-caju-pomar.html)

Lista toda diferença de comportamento ou de texto encontrada na comparação do modelo com o código
das telas. Cores, fontes, espaços e formas não estão aqui: já foram aprovados com o modelo.

**Como decidir**: a coluna "Recomendação" vale enquanto a coluna "Decisão" estiver vazia. Preencha
só onde discordar.

- **Modelo**: fazer como o modelo mostra.
- **Atual**: manter o que a aplicação faz hoje.
- **Ajuste**: nem um nem outro; a célula diz o quê.

## 1. Mudanças: o modelo faz diferente do que existe hoje

### Topo e navegação (todas as telas)

| Nº | Hoje | No modelo | Recomendação | Decisão |
|----|------|-----------|--------------|---------|
| D-01 | "Castanha" no topo é só texto. | O logotipo é um link para o Início. | Modelo | Modelo|
| D-02 | Não há caminho de navegação. | "Início / Catálogo / Ideia" acima do título. | Modelo | Modelo|
| D-03 | Na página de uma ideia e no cadastro, nenhum item do menu fica marcado. | A ideia publicada marca "Catálogo"; cadastro e rascunho marcam "Minhas ideias". | Modelo | Modelo|
| D-04 | O item atual do menu tem uma linha embaixo e negrito. | Só um fundo verde um pouco mais claro (contraste de 1,56 para 1, difícil de notar). | Ajuste: fundo do modelo mais um segundo sinal, como o negrito | Ajuste|
| D-05 | O menu do celular quebra em várias linhas. | O modelo também quebra; não mostra o botão "Menu" pedido. | Ajuste: botão "Menu" que abre os itens, o nome da pessoa e "Sair". Quem não entrou vê só "Entrar", sem o botão | Ajuste|
| D-06 | O Início tem o mesmo topo das outras telas. | O Início troca a faixa de título por uma abertura grande, com a castanha. | Modelo: o Início é a única exceção à faixa de título | Modelo|
| D-07 | Início e acesso recusado: o topo mostra o menu e "Sair" a quem já entrou. | Essas duas telas mostram sempre "Entrar", sem menu. | Atual: o topo depende de a pessoa ter entrado, não da tela | Atual|

### Início

| Nº | Hoje | No modelo | Recomendação | Decisão |
|----|------|-----------|--------------|---------|
| D-08 | Título "Castanha". | Título "Toda ideia nasce de uma semente". | Modelo | Modelo|
| D-09 | "O Castanha é o sistema de ideias de inovação do Cajuína LAB, o Laboratório de Inovação do TRE-PI. Toda ideia nasce de uma semente." | "O sistema de ideias de inovação do Cajuína LAB, o Laboratório de Inovação do TRE-PI." | Modelo | Modelo|
| D-10 | "O que você faz aqui", com três itens: "Cadastra as suas ideias.", "Avalia as ideias dos colegas, de 1 a 5 estrelas.", "Comenta e ajuda a melhorar as propostas." | Três blocos: **Cadastre** "Registre a sua ideia. Se quiser, a IA dá uma orientação."; **Avalie** "Dê de 1 a 5 estrelas às ideias dos colegas."; **Comente** "Ajude a melhorar as propostas." | Modelo | Modelo|
| D-11 | Seção "Quem pode usar": "Todos os servidores do TRE-PI, com a conta institucional. A participação é voluntária." | A seção não existe. | Ajuste: manter a frase, sem o título, abaixo dos três blocos | Ajuste|
| D-12 | Botão "Entrar com o login único do TRE-PI" (também na falha de entrada). | "Entrar com a conta institucional". | Modelo | Modelo|

### Catálogo

| Nº | Hoje | No modelo | Recomendação | Decisão |
|----|------|-----------|--------------|---------|
| D-13 | A busca só acontece ao clicar em "Buscar" ou teclar Enter. | Sem botão: a lista muda a cada letra. | Atual: manter o botão "Buscar" | **Atual** (2026-12-25) |
| D-14 | O campo de busca não tem texto de exemplo. | Exemplo "Palavra do título". Está incompleto: a busca também olha a descrição. | Ajuste: "Palavra do título ou da descrição" | Ajuste|
| D-15 | Lista em linhas; só o título é clicável. | Cartões; o cartão inteiro é clicável. | Modelo | Modelo|
| D-16 | "Nota 4,7 · 132 votos". | Selo "4,7" com "132 votos" e estrelas; a palavra "Nota" some. | Modelo, com "Nota 4,7 de 5" para leitor de tela | Modelo, com "Nota 4,7 de 5" para leitor de tela|
| D-17 | Mostra "Autor: …" quando o autor já pode ser visto. | O cartão não mostra o autor. | Atual: manter o autor no cartão | Atual|
| D-18 | "Ocultada pela moderação". | "Ocultada" (em "Minhas ideias" segue "Ocultada pela moderação"). | Atual: o mesmo texto nas duas telas | Atual|
| D-19 | "45 ideias encontradas. Mostrando 1 a 20 de 45." | "45 ideias encontradas". | Atual: com páginas, a segunda frase é útil | Atual|
| D-20 | "Nenhuma ideia encontrada. Mude a busca ou o status e tente de novo." | "Nenhuma ideia encontrada. Mude a busca ou o status." | Modelo | "Nenhuma ideia encontrada."|

### Página da ideia

| Nº | Hoje | No modelo | Recomendação | Decisão |
|----|------|-----------|--------------|---------|
| D-21 | Ordem: descrição, anexos, priorizar, curadoria, votação, IA, discussão. | Computador: votação na lateral, no alto. Celular: votação logo depois da descrição. O resto segue a ordem anexos, Gestão, curadoria, IA, discussão. | Modelo, com a ordem do teclado igual à ordem visual | Modelo, com a ordem do teclado igual à ordem visual|
| D-22 | "4,7 de 5 · 132 avaliações". | "4,7 de 5", estrelas e "132 votos". | Modelo ("votos" em todas as telas, também nos avisos ao leitor de tela) | Modelo ("votos" em todas as telas, também nos avisos ao leitor de tela)|
| D-23 | "…A nota de cada pessoa não: só a média e o número de avaliações aparecem, e só você vê a sua nota." | "…A nota de cada pessoa não: só você vê a sua." | Modelo | Modelo|
| D-24 | "Quem avaliou" mostra os nomes sempre abertos. | Os nomes ficam recolhidos e abrem com um clique. | Modelo | Modelo|
| D-25 | Sem votos, "Quem avaliou" diz "Ninguém avaliou ainda." | A parte some; fica só "Sem avaliações". | Modelo | Modelo|
| D-26 | Estrela não escolhida é vazada (☆); escolhida é cheia (★). | Todas cheias; só a cor muda (contraste de 1,38 para 1 entre elas). | Atual: a forma não pode depender só da cor (eMAG) | Atual: a forma não pode depender só da cor (eMAG)|
| D-27 | O leitor de tela ouve "4 estrelas". | Ouve "4 de 5". | Atual | Atual|
| D-28 | A imagem anexada aparece grande na página. | Miniatura cortada de 112 por 72; para ver a imagem é preciso baixar. | Ajuste: linha do modelo, com a imagem inteira e legível abaixo dela | **Ajuste** (2026-12-25): clicar no quadrado de uma imagem ou de um vídeo abre uma janela com o conteúdo. O botão "Baixar" permanece. PDF tem só "Baixar".  |
| D-29 | O nome do anexo é o link para baixar. | Botão "Baixar" ao lado do nome, com o tipo do arquivo. | Modelo | Modelo|
| D-30 | Tamanho com uma casa decimal: "822,3 KB". | KB sem casa decimal: "822 KB". | Modelo | Modelo|
| D-31 | As sugestões da IA são um texto corrido, com as quebras de linha da IA. | Lista de itens com marcadores. | Atual: a IA devolve um texto só; separá-lo exigiria mudar a API | Atual: a IA devolve um texto só; separá-lo exigiria mudar a API|
| D-32 | Priorizar: `"Título da ideia" passará de…`. | "A ideia passará de…". | Atual: no ranking, o título confirma qual ideia foi escolhida | Atual|
| D-33 | No comentário, "Ocultar comentário" vem antes de "Responder". | "Responder" vem antes. | Modelo | Modelo|
| D-34 | Respostas têm dois níveis de recuo; as mais fundas dizem "em resposta a …". | Recuo sem limite, que estreita o texto no celular. | Atual | Atual|
| D-35 | Ao responder um comentário ocultado, o rótulo diz "um comentário ocultado". | O rótulo traz o nome de quem escreveu, mesmo ocultado. | Atual: a API não entrega esse nome a quem não é do Laboratório | Atual|
| D-36 | Enviar um comentário vazio mostra "Escreva o comentário antes de enviar." | Só leva o cursor ao campo, sem mensagem. | Atual | Atual|

### Rascunho

| Nº | Hoje | No modelo | Recomendação | Decisão |
|----|------|-----------|--------------|---------|
| D-37 | "Próximo passo" (Publicar, Editar, Excluir) fica no fim da página. | Fica na lateral, no alto; no celular, depois da descrição. | Modelo | Modelo|
| D-38 | Publicar e excluir pedem confirmação na janela do navegador (OK/Cancelar). | Usam a janela do sistema: "Publicar a ideia?" com "Publicar", e "Excluir o rascunho?" com "Excluir". | Modelo | Modelo|

### Cadastrar e editar ideia

| Nº | Hoje | No modelo | Recomendação | Decisão |
|----|------|-----------|--------------|---------|
| D-39 | "Pedir avaliação da IA ao salvar" vem **marcada**. | Vem **desmarcada**. | Atual: é regra da spec 001 (FR-010 e FR-015). Adotar o modelo exige alterar aquela spec | Atual|
| D-40 | "Não inclua seu nome nem outros dados pessoais, seus ou de outras pessoas, no título, na descrição ou nos anexos." | "Não inclua dados pessoais. Nem o seu nome, nem dados de outras pessoas, no título, na descrição ou nos anexos." | Ajuste: título do modelo e frase atual. A do modelo deixa de citar os outros dados do próprio autor, exigidos pelo FR-010 da spec 001 | Ajuste: título do modelo e frase atual. A do modelo deixa de citar os outros dados do próprio autor, exigidos pelo FR-010 da spec 001|
| D-41 | O aviso de dados pessoais fica acima do formulário e o de autoria, abaixo da descrição. | Os dois ficam no quadro "Antes de escrever": na lateral no computador, acima do formulário no celular. | Modelo | Modelo|
| D-42 | "Conte o problema e a sua proposta. Até 10.000 caracteres." | "Conte o problema e a sua proposta." (o limite vai para o contador, D-58). | Modelo | Modelo|
| D-43 | "Cada ideia pode ter até 5 anexos, com até…" | "Até 5 anexos, com até…" | Modelo, com os números da configuração | Modelo, com os números da configuração|
| D-44 | Dois grupos: "Anexos já enviados", com "Excluir" (apaga na hora), e arquivos a enviar, com "Retirar". | Uma lista só, com "Retirar", que só vale ao salvar. | Atual: "Excluir" apaga na hora, e a tela deve deixar isso claro | Atual: "Excluir" apaga na hora, e a tela deve deixar isso claro|

### Minhas ideias

| Nº | Hoje | No modelo | Recomendação | Decisão |
|----|------|-----------|--------------|---------|
| D-45 | Uma lista só, com rascunhos e publicadas juntos. | Seção "Rascunhos" e, depois, seção "Publicadas" em cartões. | Modelo | Modelo|
| D-46 | Mostra "Autor: …" (sempre a própria pessoa). | Não mostra o autor. | Modelo | Modelo|

### Painel da Gestão

| Nº | Hoje | No modelo | Recomendação | Decisão |
|----|------|-----------|--------------|---------|
| D-47 | "Ideias por status" é uma tabela. | Barras com o número ao lado. | Modelo | Modelo|
| D-48 | O ranking é uma tabela com cabeçalhos (Posição, Ideia, Comunidade, Notas da IA, Ação). | Lista numerada, com selo da nota e barras da IA. | Modelo | Modelo|
| D-49 | "Ideias publicadas e não ocultadas, da maior para a menor média de estrelas; no empate, vem antes a que tem mais votos." | "Da maior para a menor média da comunidade." | Atual: explica o desempate e a ausência das ocultadas | Atual: explica o desempate e a ausência das ocultadas|
| D-50 | "Avaliação gerada automaticamente por IA; é apenas uma orientação." | "As notas da IA vão de 0 a 5 e são apenas uma orientação…". Some "gerada automaticamente". | Atual: exigido pelo FR-026 da spec 001 | Atual|
| D-51 | "execução (5 = rápida de executar)"; "Viabilidade técnica"; "sem avaliação da IA". | "execução (5 = rápida)"; "Viabilidade"; "Sem avaliação da IA". | Modelo na lista; a explicação acima dela mantém "Viabilidade técnica" | Modelo na lista; a explicação acima dela mantém "Viabilidade técnica"|
| D-52 | "…no período. Um voto conta na data da última alteração." | A segunda frase some. | Atual: sem ela, o número de votos pode parecer errado | Atual: sem ela, o número de votos pode parecer errado|
| D-53 | Números sem ponto: "1202". | Com ponto de milhar: "1.202". | Modelo | Modelo|

### Perfis

| Nº | Hoje | No modelo | Recomendação | Decisão |
|----|------|-----------|--------------|---------|
| D-54 | Ordem: explicação, Laboratório, Gestão, "Incluir pessoas". A explicação é um parágrafo só. | "Incluir pessoas" vem primeiro. Cada perfil traz a sua explicação: "Faz a curadoria e a moderação e administra estes perfis." e "Acessa o Painel da Gestão e pode priorizar ideias." | Modelo | Modelo|
| D-55 | "Conceder o perfil Gestão"; "já é do Laboratório"; "já tem o perfil Gestão"; "desativado". Ajuda: "…já entraram no catálogo… peça que entre no catálogo primeiro." Buscar com o campo vazio lista todos. | "Conceder Gestão"; "Já é do Laboratório"; "Já tem o perfil Gestão"; "Desativado". Ajuda: "…já entraram no Castanha… peça que entre primeiro." Buscar vazio não mostra nada. | Textos do modelo; a busca vazia fica como hoje | Textos do modelo; a busca vazia fica como hoje|

### Acesso recusado, página restrita e não encontrada

| Nº | Hoje | No modelo | Recomendação | Decisão |
|----|------|-----------|--------------|---------|
| D-56 | "O catálogo só aceita…"; "outro cadastro do catálogo"; "cadastro no catálogo está desativado"; "voltar a usar o catálogo". | Os mesmos textos com "Castanha" no lugar de "catálogo". | Modelo | Modelo|
| D-57 | "Voltar ao catálogo" é um link. | É um botão, com o mesmo texto e destino. | Modelo | Modelo|

## 2. Novidades: só existem no modelo

| Nº | Tela | O que o modelo acrescenta | Recomendação | Decisão |
|----|------|---------------------------|--------------|---------|
| D-58 | Cadastro | Contadores: "0 de 150 caracteres" e "0 de 10.000 caracteres". | Modelo, sem o leitor de tela falar a cada letra | Modelo, sem o leitor de tela falar a cada letra|
| D-59 | Cadastro | Botão "Cancelar", que volta a "Minhas ideias" e descarta o texto sem avisar. | Ajuste: incluir, com confirmação só se houver algo não salvo | **Ajuste** (2026-12-25) |
| D-60 | Cadastro | Aviso "Salvar não publica": "A ideia fica em rascunho, e só você a vê. Você publica quando quiser." | Modelo | Modelo|
| D-61 | Cadastro | "É opcional e serve só de orientação." antes do aviso da IA. | Modelo | Modelo|
| D-62 | Ideia | "O nome do autor fica em sigilo durante a avaliação." | Modelo, só enquanto o autor não foi revelado | Modelo, só enquanto o autor não foi revelado|
| D-63 | Ideia | "Só o Laboratório vê esta parte." (Curadoria) e "Só o autor e o Laboratório veem esta parte." (IA). | Modelo | Modelo|
| D-64 | Ideia | Quadro "Decisão da Gestão", com "Só a Gestão vê esta parte.", em volta do botão "Priorizar". | Modelo | Modelo|
| D-65 | Ideia | Selo "Ocultada pela moderação" junto do status, além do aviso que já existe. | Modelo | Modelo|
| D-66 | Minhas ideias | "Só você vê os rascunhos. Publique quando a ideia estiver pronta." e o botão "Continuar editando", que abre direto a edição. | Modelo | Modelo|
| D-67 | Minhas ideias | Nota, estrelas e votos em cada cartão. | Modelo | Modelo|
| D-68 | Minhas ideias | Barra "Etapa 3 de 6". O modelo não prevê ideia arquivada: apareceria "Etapa 0 de 6". | Ajuste: ideia arquivada não mostra a barra | Ajuste: ideia arquivada não mostra a barra|
| D-69 | Painel | "Cada barra mostra a parte do status no total de N ideias publicadas." O total não conta as ocultadas. | Ajuste: "…no total de N ideias publicadas e não ocultadas." | Ajuste: "…no total de N ideias publicadas e não ocultadas."|
| D-70 | Privacidade | Quadro "Nesta página", com atalhos para cada parte. O texto da página é igual ao atual. | Modelo | Modelo|

## 3. Ausências: existem hoje e o modelo não mostra

Recomendação para todas: **Atual** (manter, com o visual novo). O modelo é uma demonstração sem
servidor, por isso não mostra erros, esperas nem listas longas.

| Nº | Tela | O que não aparece no modelo | Decisão |
|----|------|-----------------------------|---------|
| D-71 | Todas | Atalho "Pular para o conteúdo" e avisos falados pelo leitor de tela. | |
| D-72 | Todas | Aviso "Sua sessão terminou.", com "Entrar em outra aba" e "Já entrei de novo". | |
| D-73 | Todas | Aviso de sistema fora do ar, "Carregando…" e mensagens de erro. | |
| D-74 | Início | Botão "Ver as ideias" para quem já entrou. | |
| D-75 | Catálogo | Páginas ("Anterior" e "Próxima") e "Nenhuma ideia foi publicada ainda." | |
| D-76 | Ideia | "Sua nota: 4 de 5. Escolha outra estrela para mudar." e a nota já dada quando a votação fecha. | |
| D-77 | Ideia | Avisos de quem não pode votar por ter acesso ao painel de emergência ou por ter saído do Laboratório. | |
| D-78 | Ideia | Na IA: "Anexos que a IA não considerou", nome do provedor externo, aviso de pedido cancelado e "Tentar de novo" em ideia já publicada. | |
| D-79 | Ideia | Lembrete de sigilo também na **resposta** do Laboratório a um comentário (o modelo só o mostra no comentário novo). | |
| D-80 | Ideia | Texto recusado pelo servidor continua na tela: "Seu texto não foi enviado:". | |
| D-81 | Ideia | "(Laboratório de Inovação, autor da ideia)" no histórico, quando o próprio autor fez a curadoria. | |
| D-82 | Cadastro | Recusa de arquivo grande ou acima da quantidade. O modelo descarta o excedente sem avisar. | |
| D-83 | Cadastro | Andamento ("Enviando planta.pdf…"), avisos após salvar e "Esta ideia já foi publicada e não pode mais ser alterada." | |
| D-84 | Minhas ideias | "Você ainda não cadastrou nenhuma ideia." e "Mostrando as N mais recentes, de M." Sem rascunhos ou sem publicadas, só a outra seção aparece. | |
| D-85 | Painel | Páginas do ranking, erros das datas e "Nenhuma ideia publicada ainda." | |
| D-86 | Perfis | "Mostrando N de M. Refine a busca para encontrar outras pessoas." | |
| D-87 | Privacidade | Aviso de que os prazos e o canal de contato não puderam ser carregados. | |

**Decisão da tabela acima:** Aceitar as recomendações.

## 4. Texto fora do modelo

| Nº | Situação | Recomendação | Decisão |
|----|----------|--------------|---------|
| D-88 | O modelo trocou "catálogo" por "Castanha" em algumas telas. O nome antigo do sistema continua na Privacidade (também no modelo), no aviso de fora do ar, na falha de conexão e no título da aba do acesso recusado. | Ajuste: usar "Castanha" quando a palavra é o nome do sistema. "Catálogo" continua sendo a tela com a lista de ideias | Ajuste: usar "Castanha" quando a palavra é o nome do sistema. "Catálogo" continua sendo a tela com a lista de ideias|

## 5. Encontradas no plano

Acrescentadas em 2026-12-26, como pede o FR-205. Vale a recomendação enquanto a decisão estiver vazia.
O SC-208 se aplica também a elas.

| Nº | Tela | Situação | Recomendação | Decisão |
|----|------|----------|--------------|---------|
| D-89 | Cadastro | A janela do "Cancelar" (D-59) não tem texto no modelo. | "Descartar o que não foi salvo?" "O que você escreveu ou anexou e ainda não salvou será perdido." Botões "Descartar" e "Continuar editando" | Aceita (recomendação) |
| D-90 | Ideia | A janela do anexo (D-28) não existe no modelo. | Título: o nome do anexo que a pessoa já vê. Quadrado: "Abrir a imagem …" ou "Abrir o vídeo …", para leitor de tela. Falha: "O navegador não conseguiu mostrar este arquivo. Use o botão Baixar." | Aceita (recomendação) |
| D-91 | Cadastro | A D-44 pede deixar claro que "Excluir" apaga na hora, sem dar o texto. | "Excluir apaga o anexo na hora, mesmo que você não salve o rascunho." em "Anexos já enviados" | Aceita (recomendação) |
| D-92 | Todas | A D-53 põe ponto de milhar só no Painel. | O mesmo formato nos votos e nas contagens das outras telas: "1.202 votos" | Aceita (recomendação) |
| D-93 | Todas | Hoje, ao trocar de tela, a página pode abrir já rolada, com o topo escondido. | Toda tela abre no alto. Ao voltar, o navegador retoma a posição anterior | Aceita (recomendação) |
| D-94 | Cadastro | A D-42 tira "Até 10.000 caracteres" da dica, e a D-58 impede o contador de falar. O leitor de tela ficaria sem o limite. | Manter o limite dos dois campos na descrição lida pelo leitor de tela, sem texto visível a mais | Aceita (recomendação) |

## 6. Encontradas na E8

Acrescentadas em 2026-12-28, como pede o FR-205, e decididas no mesmo dia pelo responsável.
O SC-208 se aplica também a elas.

| Nº | Tela | Hoje | No modelo | Recomendação | Decisão |
|----|------|------|-----------|--------------|---------|
| D-95 | Ideia | Na Curadoria, "Arquivar" vem antes de "Levar à gestão" e de "Marcar como priorizada": é a ordem alfabética dos códigos da API. | "Arquivar" vem depois da ação que leva a ideia adiante. | Modelo, ordenando só na tela | Modelo (2026-12-28) |
| D-96 | Ideia | No histórico, a data vem antes da mudança: "20/12/2026 · Rascunho → Em avaliação · por …". | A mudança vem primeiro; a data fica embaixo, junto de quem a fez. | Modelo | Modelo (2026-12-28) |

## O que não é diferença a decidir

- No modelo, todos veem "Painel da Gestão", "Perfis", "Priorizar" e "Mostrar também as ocultadas".
  É só para demonstração: no produto valem as permissões da spec 001.
- Os quadros "Só neste modelo", a barra preta do topo e os dados de exemplo não entram no produto.
