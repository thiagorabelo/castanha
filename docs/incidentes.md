# Procedimentos de incidente e de dados pessoais

Este documento orienta o Laboratório de Inovação e a TI do TRE-PI quando algo dá errado com dados
pessoais no Castanha. Ele atende a FR-106 (incidentes) e descreve como usar o admin para FR-001, FR-089,
FR-102, FR-107 e FR-110 da [spec 001](../specs/001-catalogo-ideias-mvp/spec.md).

**Quem faz o quê.** Cada passo começa com o responsável:

- **Laboratório**: as telas do Castanha e o admin.
- **TI**: a configuração, os contêineres, os registros técnicos (logs) e o Keycloak. A TI não entra no
  admin.

## Antes de usar o admin

O admin fica em `/admin/`. Entra nele todo membro ativo do Laboratório, com a conta institucional.

- Use-o **somente para correções que as telas não permitem**.
- As alterações feitas nele não passam pelas regras das telas, e **nenhum e-mail é enviado**. Além das
  restrições do banco de dados, valem só as proteções do próprio admin.
- Os votos e os perfis têm tratamento próprio: a média e a contagem são recalculadas, e cada mudança dos
  perfis Laboratório e Gestão é registrada.
- Toda alteração fica em "Entradas de log", com quem fez, o quê e quando, sem os valores anteriores nem os
  novos. Esse registro não pode ser editado nem apagado.
- O admin mostra o autor das ideias em votação e a nota de cada pessoa. Não os divulgue.
- Nas listas, várias colunas mostram a ideia só pelo identificador, como "Idea 1f3c…". É o mesmo que aparece
  no fim do endereço da página da ideia.
- "Sair", no alto do admin, pede confirmação e encerra também a conta institucional e as sessões em
  outros sistemas. Em computador compartilhado, sempre saia por ele.

---

## 1. Incidentes (FR-106)

Em qualquer incidente, siga as três etapas na ordem: **conter**, **registrar** e **comunicar**.
Comece a conter assim que o problema for conhecido; o registro pode ser completado depois. O Laboratório
conduz o registro e a comunicação, com os dados técnicos que pedir à TI.

### 1.1. Autoria exposta antes da hora

O autor de uma ideia "Em avaliação" ainda não revelado apareceu para quem não devia vê-lo: na
página, na lista, na busca, no painel da Gestão, num e-mail ou nos dados entregues ao navegador.

**Conter**

1. **Laboratório**: se a exposição está num conteúdo (descrição, comentário ou anexo que cita o autor),
   oculte a ideia ou o comentário pela tela de curadoria, com justificativa (FR-074).
2. **TI**: se a exposição vem de uma falha do sistema (uma tela ou um dado que mostra o autor), avalie
   se o defeito atinge outras ideias e, se preciso, tire o Castanha do ar até a correção.
3. **Laboratório**: se alguém está usando um acesso de forma indevida, desative o cadastro no admin
   (seção 2.4). A pessoa perde o acesso no pedido seguinte.
4. **Laboratório**: se o autor aparece num e-mail ainda não enviado, exclua a notificação no admin
   ("Notificações"). E-mails já entregues não podem ser recolhidos.

**Registrar**

- O que houve e por qual canal (tela, busca, e-mail, painel da Gestão, dados de rede).
- Quando começou, quando foi percebido e quando foi contido.
- Quais ideias e quais autores foram expostos.
- Quem pode ter visto o autor, se for possível saber. A TI consulta os registros técnicos.
- O que foi feito para conter e para corrigir a causa.

**Comunicar**

- Ao encarregado de dados do TRE-PI (canal definido em `PRIVACY_CONTACT`).
- Ao Laboratório de Inovação, que decide se a votação da ideia continua válida.
- Aos autores expostos.

### 1.2. Dados pessoais enviados indevidamente à IA

O conteúdo enviado à IA (título, descrição e anexos que ela consegue ler) continha dados pessoais
que não deveriam ter saído do TRE, ou o envio aconteceu quando a IA devia estar desligada. Se os dados
estavam no prompt, comece pela seção 1.3.

**Conter**

1. **Laboratório**: peça à TI que desligue a IA.
2. **TI**: defina `AI_ENABLED=false` e recrie os contêineres `backend`, `worker` e `worker-ai`. Nada mais
   é enviado; as avaliações pedidas ficam pendentes até a IA ser religada (FR-105).
3. **Laboratório**: se os dados estão publicados no Castanha, oculte a ideia ou o comentário (FR-074).
   Para eliminá-los, siga a seção 2.1.
4. **Laboratório**: se as sugestões da IA repetem os dados, edite `sugestões` da avaliação no admin
   (seção 2.1).
5. **TI**: peça à equipe responsável pelo serviço de IA do TRE que solicite ao provedor externo a
   exclusão do conteúdo, se o contrato permitir.

**Registrar**

- Quais ideias e anexos foram enviados, e quando (ver "Avaliações da IA" no admin).
- Quais dados pessoais e de quem.
- Qual provedor recebeu o conteúdo (`AI_PROVIDER_NOTICE`, também mostrado na página de privacidade) e o
  que ele faz com ele.
- O que foi feito para conter e a resposta da equipe do serviço de IA.

**Comunicar**

- Ao encarregado de dados do TRE-PI.
- Ao Laboratório de Inovação.
- Às pessoas cujos dados foram enviados.

A **TI** religa a IA (`AI_ENABLED=true`, com os mesmos contêineres recriados) somente depois que a causa
estiver entendida e corrigida.

### 1.3. Dados de pessoas no prompt da IA

Uma versão do prompt foi salva com dados de pessoas. O texto do prompt vai ao serviço de IA em **toda**
avaliação feita enquanto a versão está ativa.

**Conter**

1. **Laboratório**: em "Versões do prompt", ative outra versão, sem os dados. Marque-a, escolha a ação
   "Reativar versão" e clique em "Executar"; ou salve um texto novo. As próximas avaliações usam essa versão. As
   que já começaram terminam com a anterior.
2. **Laboratório**: em "Avaliações da IA", anote quais avaliações usaram a versão com os dados e quando
   (coluna "versão do prompt"). Depois da exclusão, essa indicação some.
3. **Laboratório**: abra a versão com os dados, clique em "Remover" e confirme. O texto deixa de existir no
   sistema, e o registro guarda só o número da versão, quem excluiu e quando. Se aparecer o aviso de que uma
   avaliação começou a usar a versão, tente de novo. A versão ativa e a nº 1 não podem ser excluídas.
4. Siga a seção 1.2 a partir do passo 4 de "Conter", com o registro e a comunicação. A IA não precisa ser
   desligada se outra versão já está ativa.

**Registrar**, além do que pede a seção 1.2: o número da versão, o período em que ela esteve ativa e as
avaliações anotadas no passo 2. Não copie os dados para o registro.

O texto excluído pode permanecer nas cópias de segurança até elas expirarem.

### 1.4. Laboratório sem nenhum membro ativo

Sem membro ativo, ninguém entra no admin nem faz a curadoria. O sistema não avisa: quem percebe é quem
precisa de um dos dois, ou teve a entrada recusada, e procura a TI.

1. **TI**: confira quem deve assumir o Laboratório e ponha o e-mail institucional dessa pessoa em
   `LAB_INITIAL_MEMBERS`. O cadastro dela não pode estar desativado: a lista não o reativa. Se estiver, use
   o e-mail de outra pessoa. Retire da lista os e-mails sem uso.
2. **TI**: recrie o contêiner `backend`.
3. **Pessoa indicada**: entre no Castanha. Se já estava com a sessão aberta, **saia e entre de novo**: o
   perfil só é concedido na entrada.
4. **Laboratório** (a pessoa indicada): em "Registros de perfis", no admin, confira a concessão, feita por
   "Sistema". Se houver outra que não era esperada, desative o cadastro (seção 2.4) e trate o caso como
   acesso indevido.
5. **Laboratório**: inclua os demais membros, pela tela de perfis. Os cadastros desativados precisam ser
   reativados antes, em "Usuários", no admin.

Assim que há um membro ativo, a lista volta a valer só no primeiro acesso de cada pessoa.

---

## 2. Passo a passo no admin

### 2.1. Eliminar dados pessoais publicados em ideias, comentários e anexos (FR-089)

A primeira medida é ocultar a ideia ou o comentário pela tela de curadoria (FR-074), o que já os retira
da vista dos demais servidores. Os dados só são eliminados quando isso for decidido.

Ideias publicadas e comentários **não podem ser excluídos**, nem no admin, para preservar votos,
respostas e registros de auditoria (FR-103). O **Laboratório** elimina os dados assim:

1. **Texto da ideia**: em "Ideias", abra a ideia e edite `título` e `descrição`. Salve.
2. **Comentário**: em "Comentários", abra o comentário e edite `texto`. Salve.
3. **Sugestões da IA**: em "Avaliações da IA", localize as da ideia (coluna `ideia`), abra cada
   avaliação concluída e edite `sugestões` se elas repetirem os dados. Salve.
4. **Anexo**: em "Anexos", abra o anexo e use "Remover". O arquivo é apagado do armazenamento
   logo depois; se a remoção falhar, a limpeza diária o apaga (FR-021).
5. **Justificativas**: se os dados estão numa justificativa de mudança de status ou de moderação,
   edite `justificativa` em "Mudanças de status" ou "Ações de moderação". É o único campo editável
   desses registros.
6. **E-mails**: notificações que citam os dados e ainda estão guardadas podem ser excluídas em
   "Notificações". As demais são apagadas no prazo de `EMAIL_RETENTION_DAYS` (FR-094).

Rascunhos podem ser excluídos por inteiro, com anexos e arquivos.

### 2.2. Pedido de eliminação dos dados de um usuário (FR-102)

O pedido chega pelo canal do encarregado de dados, que decide o que fazer. Depois da decisão:

1. **Laboratório**: informe a pessoa de que o cadastro será desativado e ela perderá o acesso ao
   Castanha. Faça isso antes de executar.
2. **Laboratório**: peça à TI que confira se o e-mail dela está em `LAB_INITIAL_MEMBERS`. Espere a
   resposta antes de seguir.
3. **TI**: se o e-mail estiver na lista, retire-o, recrie o contêiner `backend` e avise o Laboratório.
4. **Laboratório**: se a pessoa é o último membro ativo do Laboratório, inclua antes outra no perfil: em
   "Usuários", abra o cadastro da pessoa indicada, marque `Laboratório` e salve. Sem isso, ninguém entra
   mais no admin, e será preciso seguir a seção 1.4.
5. **Laboratório**: em "Usuários", marque o cadastro (ou vários), escolha a ação **"Eliminar dados
   pessoais"** e clique em "Executar". A página de confirmação repete os lembretes e avisa se o cadastro é o
   último membro ativo do Laboratório.
6. **Laboratório**: confirme. O sistema, de uma vez:
   - troca nome, login e e-mail por valores neutros ("Usuário removido" com um código);
   - desativa o cadastro, para que os dados não voltem num novo acesso;
   - apaga os e-mails de notificação destinados à pessoa, enviados ou não;
   - apaga os rascunhos dela, com anexos e arquivos;
   - retira os perfis Laboratório e Gestão, com registro, mesmo do último membro ativo;
   - mantém ideias publicadas, votos, comentários, versões do prompt e registros de auditoria, agora
     ligados aos valores neutros, e o identificador da conta no serviço de login, que barra um novo acesso.
7. **Laboratório**: trate à parte, conforme a decisão do encarregado:
   - dados pessoais escritos em textos e anexos (seção 2.1);
   - recusas de acesso com o e-mail da pessoa: em "Recusas de acesso", busque pelo e-mail e exclua.

Correções de nome ou e-mail não são feitas no admin: a pessoa corrige na conta institucional, e o
Castanha atualiza no acesso seguinte.

Se a pessoa quiser voltar depois, o **Laboratório** reativa o cadastro (`ativo`) em "Usuários". Os dados
são registrados de novo no acesso seguinte; os perfis só voltam por nova concessão.

Quem elimina os próprios dados, libera o próprio e-mail ou se desativa tem a sessão encerrada na hora.

### 2.3. Conta institucional recriada ou e-mail que passou a outra pessoa (FR-110)

A pessoa tenta entrar e vê a mensagem para procurar o Laboratório de Inovação Cajuína LAB (recusa
`cadastro`): o e-mail já pertence a um cadastro com outra identificação no serviço de login.

1. **Laboratório**: confira a identidade de quem pediu a liberação. A pessoa entrará como usuário novo
   com esse e-mail. Se houver dúvida sobre a conta institucional, peça à TI que a confira no Keycloak.
2. **Laboratório**: se o e-mail passou a **outra pessoa**, peça à TI que confira se ele está em
   `LAB_INITIAL_MEMBERS`. Espere a resposta antes de seguir; senão, a nova pessoa receberia o perfil
   Laboratório ao entrar.
3. **TI**: se o e-mail estiver na lista, retire-o, recrie o contêiner `backend` e avise o Laboratório.
4. **Laboratório**: em "Usuários", marque o cadastro antigo, escolha a ação **"Liberar e-mail"** e clique
   em "Executar". A página de confirmação avisa se o e-mail está em `LAB_INITIAL_MEMBERS` e se o cadastro é o
   último membro ativo do Laboratório. Nesse último caso, inclua antes outra pessoa no perfil.
5. **Laboratório**: confirme. O e-mail e o login do cadastro antigo passam a valores neutros, ele é
   desativado e os e-mails ainda não enviados a ele são apagados. Nome, ideias (inclusive rascunhos),
   votos, comentários e perfis ficam no cadastro antigo, sem efeito.
6. **Laboratório**: peça à pessoa que entre de novo. Ela entra como usuário novo, sem as ideias, os votos
   e os perfis antigos.
7. **Laboratório**: se ela deve ter os perfis Laboratório ou Gestão, conceda-os de novo, pela tela de
   perfis ou em "Usuários" no admin. O Laboratório volta sozinho se o e-mail ainda estiver em
   `LAB_INITIAL_MEMBERS`.

Como a pessoa vira um usuário novo, ela poderia votar de novo em ideias que já avaliou. Se isso
acontecer, o **Laboratório** pode corrigir os votos em "Votos"; a média e a contagem são recalculadas.

### 2.4. Contas de setor e desativação de acesso (FR-001, FR-009)

Contas usadas por várias pessoas (contas de setor) são proibidas. Quando uma for identificada, o
**Laboratório** a desativa:

1. Em "Usuários", abra o cadastro, desmarque `ativo` e salve.
2. A conta perde o acesso no pedido seguinte e não consegue entrar de novo. A tela a orienta a procurar o
   Laboratório.
3. Votos e comentários já feitos permanecem. Se for decidido removê-los, exclua os votos em "Votos"
   (a média e a contagem são recalculadas) e edite os comentários (seção 2.1).

O mesmo passo serve para cortar o acesso de qualquer pessoa num incidente (seção 1). Para reativar um
cadastro, marque `ativo` e salve.

O admin **não impede nem avisa** ao desativar o último membro ativo do Laboratório. Inclua antes outra
pessoa no perfil; senão, será preciso seguir a seção 1.4.

### 2.5. Recusas de acesso e trocas de e-mail (FR-102, FR-107)

O **Laboratório** consulta os dois registros no admin:

- **"Recusas de acesso"**: tentativas de entrar com conta de fora do TRE-PI, só com o e-mail, a data e a
  hora. São apagadas no prazo de `ACCESS_REFUSAL_RETENTION_DAYS`. Podem ser excluídas antes, se o
  encarregado de dados decidir.
- **"Trocas de e-mail"**: quem entrou com um e-mail diferente do que estava no cadastro, e quando, sem os
  e-mails. É só para leitura.

Se uma troca parecer indevida, o **Laboratório** pede à **TI** que confira a conta no Keycloak e, enquanto
isso, pode desativar o cadastro (seção 2.4).
