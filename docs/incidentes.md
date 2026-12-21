# Procedimentos de incidente e de dados pessoais

Este documento orienta a TI do TRE-PI e o Laboratório de Inovação quando algo dá errado com dados
pessoais no Catálogo de Ideias de Inovação. Ele atende a FR-106 (incidentes) e descreve como usar o
painel de emergência para FR-089, FR-102, FR-110 e FR-001.

O painel de emergência fica em `/admin/`. Só entra quem tem o e-mail em `EMERGENCY_ADMIN_USERS` e o
cadastro ativo. Ele não passa pelas regras do sistema: só as restrições do banco de dados valem e
nenhum e-mail é enviado. As exceções são os votos (a média é recalculada) e os perfis Laboratório e
Gestão (cada mudança é registrada). Toda alteração fica no registro do painel ("Entradas de log"),
com quem fez, o quê e quando, sem os valores anteriores.

---

## 1. Incidentes (FR-106)

Em qualquer incidente, siga as três etapas na ordem: **conter**, **registrar** e **comunicar**.
Comece a conter assim que o problema for conhecido; o registro pode ser completado depois.

### 1.1. Autoria exposta antes da hora

O autor de uma ideia "Em avaliação" ainda não revelado apareceu para quem não devia vê-lo: na
página, na lista, na busca, no painel da Gestão, num e-mail ou nos dados entregues ao navegador.

**Conter**

1. Se a exposição está num conteúdo (descrição, comentário ou anexo que cita o autor), o Laboratório
   oculta a ideia ou o comentário pela tela de curadoria, com justificativa (FR-074).
2. Se a exposição vem de uma falha do sistema (uma tela ou um dado que mostra o autor), a TI avalia
   se o defeito atinge outras ideias e, se preciso, tira o catálogo do ar até a correção.
3. Se alguém está usando um acesso de forma indevida, a TI desativa o cadastro no painel de
   emergência (seção 2.4). A pessoa perde o acesso no pedido seguinte.
4. Se o autor aparece num e-mail ainda não enviado, a TI exclui a notificação no painel
   ("Notificações"). E-mails já entregues não podem ser recolhidos.

**Registrar**

- O que houve e por qual canal (tela, busca, e-mail, painel da Gestão, dados de rede).
- Quando começou, quando foi percebido e quando foi contido.
- Quais ideias e quais autores foram expostos.
- Quem pode ter visto o autor, se for possível saber.
- O que foi feito para conter e para corrigir a causa.

**Comunicar**

- Ao encarregado de dados do TRE-PI (canal definido em `PRIVACY_CONTACT`).
- Ao Laboratório de Inovação, que decide se a votação da ideia continua válida.
- Aos autores expostos.

### 1.2. Dados pessoais enviados indevidamente à IA

O conteúdo enviado à IA (título, descrição e anexos que ela consegue ler) continha dados pessoais
que não deveriam ter saído do TRE, ou o envio aconteceu quando a IA devia estar desligada.

**Conter**

1. Desligue a IA: defina `AI_ENABLED=false` e recrie os contêineres `backend`, `worker` e
   `worker-ai`. Nada mais é enviado; as avaliações pedidas ficam pendentes até a IA ser religada
   (FR-105).
2. Se os dados estão publicados no catálogo, o Laboratório oculta a ideia ou o comentário
   (FR-074). Para eliminá-los, siga a seção 2.1.
3. Se as sugestões da IA repetem os dados, edite `sugestões` da avaliação no painel (seção 2.1).
4. Peça à equipe responsável pelo serviço de IA do TRE que solicite ao provedor externo a exclusão
   do conteúdo, se o contrato permitir.

**Registrar**

- Quais ideias e anexos foram enviados, e quando (ver "Avaliações da IA" no painel).
- Quais dados pessoais e de quem.
- Qual provedor recebeu o conteúdo (`AI_PROVIDER_NOTICE`) e o que ele faz com ele.
- O que foi feito para conter e a resposta da equipe do serviço de IA.

**Comunicar**

- Ao encarregado de dados do TRE-PI.
- Ao Laboratório de Inovação.
- Às pessoas cujos dados foram enviados.

Religue a IA somente depois que a causa estiver entendida e corrigida.

---

## 2. Passo a passo da TI no painel de emergência

### 2.1. Eliminar dados pessoais publicados em ideias, comentários e anexos (FR-089)

A primeira medida é do Laboratório: ocultar a ideia ou o comentário (FR-074), o que já os retira da
vista dos demais servidores. A TI só elimina os dados quando isso for decidido.

Ideias publicadas e comentários **não podem ser excluídos**, nem no painel, para preservar votos,
respostas e registros de auditoria (FR-103). Os dados são eliminados assim:

1. **Texto da ideia**: em "Ideias", abra a ideia e edite `título` e `descrição`. Salve.
2. **Comentário**: em "Comentários", abra o comentário e edite `texto`. Salve.
3. **Sugestões da IA**: em "Avaliações da IA", filtre pela ideia (campo `ideia`), abra cada
   avaliação concluída e edite `sugestões` se elas repetirem os dados. Salve.
4. **Anexo**: em "Anexos", selecione o anexo e use "Excluir". O arquivo é apagado do armazenamento
   logo depois; se a remoção falhar, a limpeza diária o apaga (FR-021).
5. **Justificativas**: se os dados estão numa justificativa de mudança de status ou de moderação,
   edite `justificativa` em "Mudanças de status" ou "Ações de moderação". É o único campo editável
   desses registros.
6. **E-mails**: notificações que citam os dados e ainda estão guardadas podem ser excluídas em
   "Notificações". As demais são apagadas no prazo de `EMAIL_RETENTION_DAYS` (FR-094).

Rascunhos podem ser excluídos por inteiro, com anexos e arquivos.

### 2.2. Pedido de eliminação dos dados de um usuário (FR-102)

O pedido chega pelo canal do encarregado de dados, que decide o que fazer. Depois da decisão:

1. **Informe a pessoa** de que o cadastro será desativado e ela perderá o acesso ao catálogo. Faça
   isso antes de executar.
2. **Retire o e-mail dela das listas** `LAB_INITIAL_MEMBERS` e `EMERGENCY_ADMIN_USERS`, se estiver
   em alguma, e aplique a configuração.
3. Em "Usuários", marque o cadastro (ou vários), escolha a ação **"Eliminar dados pessoais"** e
   clique em "Ir". A página de confirmação lembra os passos 1 e 2 e avisa se o cadastro é o último
   membro ativo do Laboratório.
4. Confirme. O sistema, de uma vez:
   - troca nome, login e e-mail por valores neutros ("Usuário removido" com um código);
   - desativa o cadastro, para que os dados não voltem num novo acesso;
   - apaga os e-mails de notificação destinados à pessoa, enviados ou não;
   - apaga os rascunhos dela, com anexos e arquivos;
   - retira os perfis Laboratório e Gestão, com registro, mesmo do último membro ativo;
   - mantém ideias publicadas, votos, comentários e registros de auditoria, agora ligados aos
     valores neutros, e o identificador da conta no serviço de login, que barra um novo acesso.
5. Se ela era o último membro ativo do Laboratório, inclua outra pessoa no perfil Laboratório: em
   "Usuários", abra o cadastro da pessoa indicada, marque `Laboratório` e salve.
6. Trate à parte, conforme a decisão do encarregado:
   - dados pessoais escritos em textos e anexos (seção 2.1);
   - recusas de acesso com o e-mail da pessoa: em "Recusas de acesso", busque pelo e-mail e exclua.

Correções de nome ou e-mail não são feitas no painel: a pessoa corrige na conta institucional, e o
catálogo atualiza no acesso seguinte.

Se a pessoa quiser voltar depois, reative o cadastro (`ativo`) em "Usuários". Os dados são
registrados de novo no acesso seguinte; os perfis só voltam por nova concessão.

### 2.3. Conta institucional recriada ou e-mail que passou a outra pessoa (FR-110)

A pessoa tenta entrar e vê a mensagem para procurar a TI (recusa `cadastro`): o e-mail já pertence
a um cadastro com outra identificação no serviço de login.

1. **Confira a identidade** de quem pediu a liberação, pelos meios usuais da TI. A pessoa entrará
   como usuário novo com esse e-mail.
2. Se o e-mail passou a **outra pessoa**, retire-o de `LAB_INITIAL_MEMBERS` e
   `EMERGENCY_ADMIN_USERS` antes de continuar; senão, a nova pessoa herdaria esses acessos.
3. Em "Usuários", marque o cadastro antigo, escolha a ação **"Liberar e-mail"** e clique em "Ir". A
   página de confirmação avisa se o e-mail está numa das listas e se o cadastro é o último membro
   ativo do Laboratório.
4. Confirme. O e-mail e o login do cadastro antigo passam a valores neutros, ele é desativado e os
   e-mails ainda não enviados a ele são apagados. Nome, ideias (inclusive rascunhos), votos,
   comentários e perfis ficam no cadastro antigo, sem efeito.
5. Peça à pessoa que entre de novo. Ela entra como usuário novo, sem as ideias, os votos e os perfis
   antigos.
6. Se ela deve ter os perfis Laboratório ou Gestão, conceda-os de novo, pela tela de perfis do
   Laboratório ou em "Usuários" no painel. O Laboratório volta sozinho se o e-mail ainda estiver em
   `LAB_INITIAL_MEMBERS`.

Como a pessoa vira um usuário novo, ela poderia votar de novo em ideias que já avaliou. Se isso
acontecer, a TI pode corrigir os votos em "Votos"; a média é recalculada.

### 2.4. Contas de setor e desativação de acesso (FR-001, FR-009)

Contas usadas por várias pessoas (contas de setor) são proibidas. Quando uma for identificada:

1. Em "Usuários", abra o cadastro, desmarque `ativo` e salve.
2. A conta perde o acesso no pedido seguinte e não consegue entrar de novo.
3. Votos e comentários já feitos permanecem. Se for decidido removê-los, exclua os votos em "Votos"
   (a média é recalculada) e edite os comentários (seção 2.1).

O mesmo passo serve para cortar o acesso de qualquer pessoa num incidente (seção 1). A desativação
não é impedida para o último membro ativo do Laboratório; nesse caso, inclua outra pessoa no perfil.

### 2.5. Acesso ao painel

- Para dar ou retirar o acesso de alguém da TI, altere `EMERGENCY_ADMIN_USERS` e recrie o contêiner
  `backend`. Não há como fazer isso pelo próprio painel.
- Quem tem acesso ao painel não vota nem muda voto no catálogo enquanto tiver esse acesso (FR-037).
- "Sair", no alto do painel, pede confirmação e encerra também a conta institucional e as sessões em
  outros sistemas. Em computador compartilhado, sempre saia por ele.
