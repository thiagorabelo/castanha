# Checklist de Segurança, Anonimato, LGPD e Acessibilidade: Admin do Laboratório e Prompt da IA Editável

**Purpose**: avaliar se os requisitos de acesso ao admin, anonimato do autor, proteção de dados pessoais, prompt da IA, acessibilidade do editor e publicação estão completos, claros e coerentes. Portão formal antes de `/speckit-tasks`.
**Created**: 2026-12-29
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md) · [research.md](../research.md) · [data-model.md](../data-model.md) · [contracts/admin.md](../contracts/admin.md) · [quickstart.md](../quickstart.md)

**Note**: este checklist foi gerado pelo comando `/speckit-checklist` a partir do contexto e dos requisitos da funcionalidade.
**Review Ownership**: este checklist pertence a quem revisa. Marque um item com `[x]` somente quando concluir que o critério de qualidade do requisito foi atendido.
**Marker Semantics**: `[x]` significa que o critério foi revisado e está satisfeito quanto à qualidade do requisito. Não significa que a implementação está pronta.

## Completude dos Requisitos

- [x] CHK301 Está definido o que fazer se um prompt salvo contiver dados de pessoas, já que as versões não podem ser alteradas nem excluídas e o texto é enviado à IA (contenção, eliminação, registro e comunicação)? [Gap, Recovery, Spec §FR-315, §FR-322, Constituição §V]
  - **Achado (2026-12-30)**: o Laboratório ativa outra versão e exclui a que tem os dados. Spec FR-328 e casos de borda; o incidente segue FR-106 da 001 (FR-324).
- [x] CHK302 Está definido se quem usava o painel pela lista antiga pode votar nas ideias já em votação, cujo autor pode ter visto, dado que o ex-membro do Laboratório não pode (FR-036 da 001)? [Gap, Spec §FR-304, §US1 cenário 10, Constituição §III]
  - **Achado (2026-12-30)**: podem votar. Não há produção, então ninguém viu autores reais. Spec, Assumptions, "Ainda sem produção".
- [x] CHK303 Há requisitos para voltar à versão anterior do sistema em caso de problema: quem entra no admin, qual prompt vale, o que ocorre com as versões criadas e com as avaliações feitas nesse intervalo? [Gap, Recovery, Plan §Publicação, Research §R305]
  - **Achado (2026-12-30)**: não é definida, porque não há produção; rever se ela começar antes. Spec, Assumptions; plano, "Publicação".
- [x] CHK304 A spec define os requisitos de acessibilidade da tela do prompt além do teclado (contraste nos temas claro e escuro, nomes para leitor de tela, telas estreitas e área de toque) ou registra o que fica de fora? Hoje, contraste e nomes aparecem só na pesquisa e no contrato. [Gap, Spec §FR-314, Contrato §Editor, Constituição §IV]
  - **Achado (2026-12-30)**: spec FR-314: contraste, nomes, 320 px e botões de 44 px. Os controles padrão do admin ficam de fora.
- [x] CHK305 A lista de proteções de FR-305 está completa em relação ao ADR 0006 que será substituído, incluindo as que ela não cita (usuário sem exclusão, histórico de perfis somente leitura, só a justificativa editável nos registros de status e moderação)? [Completeness, Spec §FR-305, Research §R311]
  - **Achado (2026-12-30)**: lista completa em FR-305, conferida com o ADR 0006 e o código atual do admin.
- [x] CHK306 Os requisitos da 001 que mudam estão todos identificados, e não só FR-006, FR-036 e FR-037 (por exemplo, FR-001, FR-005, FR-007, FR-009, FR-035, FR-060, FR-089, FR-100, FR-102, FR-107, FR-108 e FR-110)? [Completeness, Spec §Contexto, §FR-324, Research §R312]
  - **Achado (2026-12-30)**: lista em FR-324, levantada na spec 001. FR-036 não muda.
- [x] CHK307 Está definido se a página de privacidade informa o novo dado pessoal guardado (quem criou e quem reativou cada versão do prompt), com finalidade, prazo e quem o vê? [Gap, Spec §FR-311, §FR-315, §FR-317, Constituição §V]
  - **Achado (2026-12-30)**: FR-311 e contrato, "Textos do frontend": finalidade, prazo e quem vê.
- [x] CHK308 Está definido se quem já votou deve ser avisado de que o Laboratório passa a ver e corrigir as notas individuais, ou se basta a página de privacidade atualizada? [Gap, Spec §FR-303, §FR-311]
  - **Achado (2026-12-30)**: não há votantes a avisar; basta a página de privacidade. Spec, Assumptions.
- [x] CHK309 A spec justifica cada campo ou passo da tela nova do prompt, como a constituição exige que seja feito na especificação? [Gap, Constituição §IV, Plan §Constitution Check]
  - **Achado (2026-12-30)**: nova seção "Justificativa dos campos e passos" na spec.

## Clareza dos Requisitos

- [x] CHK310 Está claro se o admin conta como "tela" em SC-302, que afirma que ninguém recebe notas individuais, e se essa garantia vale só durante a votação ou sempre, como em FR-303? [Ambiguity, Spec §SC-302, §FR-303]
  - **Achado (2026-12-30)**: SC-302 vale fora do admin; a nota de outra pessoa nunca aparece, em nenhum momento.
- [x] CHK311 A expressão "o pedido seguinte é negado" está definida para os dois casos (perda do perfil e desativação), inclusive quando há um formulário aberto e ainda não salvo? [Clarity, Spec §FR-301, §US1 cenário 4, Contrato §Acesso]
  - **Achado (2026-12-30)**: FR-301 e casos de borda; o envio de um formulário aberto é negado e nada é salvo.
- [x] CHK312 Está claro o que o registro mostra como "o quê" na alteração de um voto, sabendo que não guarda valores anteriores, inclusive quando o membro age sobre a própria ideia? [Clarity, Spec §FR-305, §SC-303, §US1 cenário 8]
  - **Achado (2026-12-30)**: FR-305: tipo e identificador do item, ação e campos, sem valores; igual para a própria ideia.
- [x] CHK313 A contagem dos 10.000 caracteres e a comparação de "texto que não mudou" estão definidas quanto a quebras de linha e espaços das pontas, e é explícito que esses espaços são retirados do texto salvo? [Clarity, Spec §FR-321, Research §R309, Data Model §PromptVersion]
  - **Achado (2026-12-30)**: FR-321: espaços das pontas retirados, quebra de linha conta como um caractere.
- [x] CHK314 A spec distingue a garantia dada (a parte fixa é sempre enviada) da que não é dada (a IA obedecer a ela), como faz a pesquisa? [Clarity, Spec §FR-320, §SC-306, Research §R303]
  - **Achado (2026-12-30)**: FR-320: garante o envio, não a obediência.

## Consistência entre Documentos

- [x] CHK315 SC-309 (procedimentos do admin sem precisar da TI) é compatível com os procedimentos de eliminar dados e liberar e-mail, que mandam retirar o e-mail de `LAB_INITIAL_MEMBERS`, uma configuração que cabe à TI? [Conflict, Spec §SC-309, §FR-307, Spec 001 §FR-102, §FR-110]
  - **Achado (2026-12-30)**: SC-309 cobre só os passos no admin; a configuração é da TI, a pedido do Laboratório (FR-307).
- [x] CHK316 A concessão de FR-306 ("uma pessoa da lista DEVE receber o perfil") está descrita da mesma forma para logins simultâneos na spec, na pesquisa (em um caso limite, dois recebem) e no plano ("só um recebe")? [Conflict, Spec §FR-306, Research §R302, Plan §E2]
  - **Achado (2026-12-30)**: FR-306 e plano, E2: ao menos uma recebe; duas, em casos raros, é aceito.
- [x] CHK317 SC-305 (100% das concluídas indicam a versão) é compatível com a decisão de não exigir isso no banco e de permitir que a situação seja mudada à mão no admin? [Conflict, Spec §SC-305, §FR-319, Research §R307]
  - **Achado (2026-12-30)**: SC-305 exclui as marcadas à mão e as de versão excluída.
- [x] CHK318 O tratamento das avaliações anteriores é o mesmo em FR-319 (só as concluídas) e na pesquisa e no modelo de dados (também as em andamento e com falha)? [Consistency, Spec §FR-319, Research §R305, Data Model §Migração]
  - **Achado (2026-12-30)**: FR-319 agora inclui as em andamento e com falha, como a pesquisa.
- [x] CHK319 SC-307 e a busca do quickstart são compatíveis com o teste planejado da variável antiga, que precisa citar `EMERGENCY_ADMIN_USERS`, e com a exclusão de toda a pasta de ADRs, onde ficará o 0011? [Conflict, Spec §SC-307, Plan §E1, Quickstart §7]
  - **Achado (2026-12-30)**: SC-307 lista as exceções; a busca do quickstart passa a incluir o ADR 0011.
- [x] CHK320 O texto de privacidade previsto no contrato cobre tudo o que FR-307 passa ao Laboratório, incluindo eliminar dados, liberar e-mail e o trecho atual que diz que a TI desativa acessos? [Consistency, Spec §FR-311, §FR-307, Contrato §Textos do frontend]
  - **Achado (2026-12-30)**: FR-311 e contrato, uma linha por seção da página.
- [x] CHK321 A ausência de menção à TI na página de privacidade é coerente com o acesso direto dela ao banco, aos arquivos e às cópias de segurança, reconhecido nas premissas? [Conflict, Spec §US3 cenário 4, §Assumptions, Constituição §V]
  - **Achado (2026-12-30)**: decidido não citar o acesso técnico. Spec, Clarifications de 2026-12-30, FR-311 e Assumptions.
- [x] CHK322 Está claro em todos os documentos que `LAB_INITIAL_MEMBERS` concede o perfil, e não o acesso ao admin, sem contradizer a proibição de lista de autorizados na constituição? [Consistency, Spec §FR-302, §FR-306, §Assumptions, Constituição §III]
  - **Achado (2026-12-30)**: FR-302 diz que a lista concede o perfil, não o acesso.
- [x] CHK323 As decisões já tomadas sobre o acesso estão escritas sem contradição em todos os documentos: todo membro ativo do Laboratório entra, sem restrição nova nem para o autor da ideia; a desativação do último membro não é impedida; a recusa cita o "Laboratório de Inovação Cajuína LAB", sem contato? [Consistency, Spec §FR-301, §FR-312, §FR-326, §Edge Cases, Contrato]
  - **Achado (2026-12-30)**: conferido; FR-326 passou a ressalvar as regras das versões. A retirada do perfil do último membro continua recusada.
- [x] CHK324 As decisões já tomadas sobre o prompt e o editor estão escritas sem contradição, inclusive nas premissas da spec, que ainda tratam o EasyMDE como preferência: sem motivo nem aviso; só a versão editável registrada; EasyMDE 2.21.0 com 8 botões; Font Awesome Free 7.3.1 no estilo "solid"; tudo guardado no projeto? [Consistency, Spec §FR-315, §FR-319, §Assumptions, Research §R308, Contrato §Editor]
  - **Achado (2026-12-30)**: a premissa do editor deixou de ser preferência. **Mudou uma decisão**: versões agora podem ser excluídas (FR-328).

## Qualidade dos Critérios de Aceitação

- [x] CHK325 "Utilizável como texto simples" e "nenhum pedido a outro endereço" têm critérios verificáveis para falhas parciais (script, estilo ou ícones) e para textos com imagens ou links externos? [Measurability, Spec §FR-314, §SC-308, Contrato §Editor]
  - **Achado (2026-12-30)**: FR-314 e SC-308: script, estilo, ícones, e texto com imagens e links externos.
- [x] CHK326 Cada critério de sucesso tem uma forma de medição prevista no plano ou no quickstart, incluindo os 2 minutos de SC-304 e os procedimentos de incidente de SC-309? [Acceptance Criteria, Spec §SC-304, §SC-309, Quickstart]
  - **Achado (2026-12-30)**: tabela "Como cada critério de sucesso é medido" no quickstart.

## Cobertura de Cenários

- [x] CHK327 A spec diz que falhas ou respostas ruins causadas por um prompt não impedem salvar nem publicar ideias em um requisito numerado, e não só nos casos de borda, e define o que o autor vê e como o Laboratório percebe o problema? [Coverage, Gap, Spec §Edge Cases, Constituição §II]
  - **Achado (2026-12-30)**: novo FR-327. O Laboratório percebe pela lista de avaliações do admin; não há aviso automático.
- [x] CHK328 Está especificado o resultado quando o membro age sobre si mesmo (desativar-se, retirar o próprio perfil, eliminar os próprios dados, liberar o próprio e-mail), com o que ele vê e o que fica registrado? A pesquisa trata disso; a spec, só em parte. [Coverage, Spec §Edge Cases, §FR-305, Research §R301]
  - **Achado (2026-12-30)**: casos de borda, "Membro do Laboratório age sobre si mesmo no admin".
- [x] CHK329 Estão definidas as mudanças simultâneas que envolvem reativação (duas reativações, ou uma reativação durante a edição de outra pessoa) e uma nova mudança entre o aviso e o segundo salvamento? [Coverage, Spec §FR-317, §FR-321, Research §R310]
  - **Achado (2026-12-30)**: FR-321 e casos de borda: duas reativações, reativação durante a edição e nova mudança após o aviso.
- [x] CHK330 A recuperação do Laboratório está completa: quem percebe que não há membro ativo, o que a TI faz se a lista estiver vazia ou só tiver cadastros desativados, e se quem já está com a sessão aberta precisa entrar de novo? [Recovery, Spec §FR-306, §Edge Cases, Quickstart §3]
  - **Achado (2026-12-30)**: casos de borda, "Laboratório sem nenhum membro ativo".

## Dependências, Premissas e Publicação

- [x] CHK331 A ordem da publicação define quem confere os membros ativos antes, quando o Laboratório é avisado e orientado, e o que ocorre com as avaliações em andamento quando o processamento é parado? [Completeness, Plan §Publicação, Research §R305]
  - **Achado (2026-12-30)**: plano, "Publicação": responsável por cada passo e destino das avaliações em andamento.
- [x] CHK332 O risco de alguém trocar o próprio e-mail por um da lista, agora com alcance sobre o admin, o autor e as notas, está registrado como aceito na spec, e não só no conteúdo previsto para o ADR? [Assumption, Spec §FR-306, §Assumptions, Research §R311]
  - **Achado (2026-12-30)**: spec, Assumptions, "E-mail alterável no Keycloak".
- [x] CHK333 A entrega dos arquivos do editor em produção está registrada como condição para a implantação, e não só como limitação conhecida do plano? [Dependency, Plan §Publicação, Spec §FR-314]
  - **Achado (2026-12-30)**: spec, Assumptions, "Condição para a implantação"; plano, "Publicação".
- [x] CHK334 Está definido quem acompanha falhas de segurança do EasyMDE e do Font Awesome, guardados no projeto e atualizados à mão, e quando os atualiza? [Gap, Dependency, Research §R308, §R311, Plan §E6]
  - **Achado (2026-12-30)**: quem mantém o projeto, antes de cada publicação. Spec, Assumptions; pesquisa, R308.
- [x] CHK335 O teste do prompt fora da produção tem as condições descritas: ambiente ligado à IA do TRE, quem do Laboratório tem acesso a ele, somente ideias fictícias e onde o resultado é guardado? [Dependency, Spec §FR-323, Quickstart §Testar um prompt novo]
  - **Achado (2026-12-30)**: FR-323 e quickstart: ambiente da TI, perfil Laboratório, ideias fictícias, registro guardado pelo Laboratório.

## Notes

- Marque itens com `[x]` somente depois que a revisão confirmar que o critério de qualidade do requisito foi atendido
- Deixe desmarcados os itens que ainda precisam de esclarecimento, correção ou avaliação de quem revisa
- Maior risco, a revisar primeiro: CHK301, CHK302, CHK303, CHK310, CHK315, CHK316, CHK321 e CHK327
- CHK323 e CHK324 tratam de decisões já tomadas: avalie só a clareza e a coerência do texto, sem reabri-las
- `/speckit-implement` lê o estado das caixas como portão e não deve alterar as marcações
- `checklists/requirements.md` tem ciclo de vida próprio, mantido por `/speckit-specify` e `/speckit-clarify`
- Registre comentários e achados junto ao item, com links para os documentos relevantes
- `[Conflict]` indica uma possível divergência encontrada na leitura dos documentos; cabe a quem revisa confirmá-la
- A numeração começa em CHK301 para não repetir a da 001 (CHK001 a CHK054)
