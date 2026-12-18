# Checklist de Anonimato, Segurança e LGPD: Catálogo de Ideias de Inovação do TRE-PI — MVP

**Purpose**: avaliar se os requisitos de anonimato do autor, proteção de dados pessoais, uso da IA e tratamento de anexos estão completos, claros e coerentes. Portão formal antes de `/speckit-tasks`.
**Created**: 2026-12-18
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md) · [research.md](../research.md) · [data-model.md](../data-model.md) · [contracts/](../contracts/)

**Note**: este checklist foi gerado pelo comando `/speckit-checklist` a partir do contexto e dos requisitos da funcionalidade.
**Review Ownership**: este checklist pertence a quem revisa. Marque um item com `[x]` somente quando concluir que o critério de qualidade do requisito foi atendido.
**Marker Semantics**: `[x]` significa que o critério foi revisado e está satisfeito quanto à qualidade do requisito. Não significa que a implementação está pronta.

## Completude dos Requisitos

- [ ] CHK001 Há requisito que proíba o Laboratório de divulgar a autoria pelo sistema (comentários, justificativas), como determina o Princípio III? [Gap, Constituição §III, Spec §FR-060]
- [ ] CHK002 O acesso administrativo aos dados (rota `/admin`, banco, armazenamento de arquivos) tem requisitos de quem pode usá-lo e do que pode ver, incluindo autoria e notas individuais? [Gap, Research §R9, Spec §FR-035, §FR-060]
- [ ] CHK003 Os prazos de retenção e de descarte estão definidos para cada dado pessoal armazenado, incluindo e-mails já enviados e registros de auditoria? [Gap, Spec §Assumptions, Data Model §Notification]
- [ ] CHK004 Está especificado o que acontece com os arquivos armazenados quando um anexo ou um rascunho é excluído? [Gap, Spec §FR-019, §FR-021]
- [ ] CHK005 Há requisito de informar aos servidores quais dados são tratados, para qual finalidade e quem os vê (por exemplo, que o nome de quem vota é público e que o Laboratório vê o autor)? [Gap, Spec §FR-002, §FR-035]
- [ ] CHK006 Estão definidos requisitos para o atendimento de direitos do titular (acesso, correção, eliminação) ou sua exclusão do escopo está registrada? [Gap, Constituição §V]
- [ ] CHK007 Está definido que dados pessoais podem aparecer em registros técnicos (logs e mensagens de erro), inclusive a associação entre autor e ideia não revelada? [Gap, Spec §FR-060]

## Clareza dos Requisitos

- [ ] CHK008 O termo "identidade do autor" está definido com a lista dos dados que abrange (nome, e-mail, login, identificadores internos)? [Clarity, Spec §FR-060, §SC-006]
- [ ] CHK009 Os formatos de "imagem" e "vídeo" aceitos estão enumerados na spec, com a situação do SVG explicitada? [Clarity, Spec §FR-012, Research §R5]
- [ ] CHK010 O alcance da remoção de metadados em PDF está delimitado (por exemplo, autor de anotações, EXIF de imagens internas, arquivos embutidos)? [Clarity, Spec §FR-028, Research §R5]
- [ ] CHK011 Está claro se a regra "nenhum dado do autor enviado à IA" inclui nomes escritos pelo próprio autor no título, na descrição ou no conteúdo dos anexos? [Ambiguity, Spec §FR-017, §SC-007]
- [ ] CHK012 Está claro se a Gestão pode ver só as notas da IA ou também as sugestões? [Ambiguity, Spec §FR-025, §FR-084]
- [ ] CHK013 A expressão "a partir da próxima ação", usada para a perda de perfil, está definida para páginas já abertas e downloads em andamento? [Clarity, Spec §US5 cenários 11 e 12]

## Consistência entre Documentos

- [ ] CHK014 O aviso ao autor sobre dados que o identifiquem é coerente entre FR-028 (só ao anexar vídeo) e os Edge Cases (conteúdo visível de qualquer anexo)? [Conflict, Spec §FR-028, §Edge Cases]
- [ ] CHK015 O critério "o nome do autor nunca aparece" na matriz de visibilidade é compatível com a exibição do nome nos comentários que o próprio autor escreve? [Conflict, Spec §FR-041, §FR-042, §SC-006, Contrato api.md §Matriz de visibilidade]
- [ ] CHK016 Os dados de usuário previstos no modelo (login, último acesso) são compatíveis com a lista fechada de dados pessoais de FR-002 e com o plano ("só `sub`, nome e e-mail")? [Conflict, Spec §FR-002, Data Model §User, Plan §Constitution Check]
- [ ] CHK017 A regra de e-mail ao autor a cada mudança de status é coerente com a exceção para mudanças feitas pelo próprio autor quando ele é do Laboratório? [Conflict, Spec §FR-073, §FR-079, Contrato notifications.md §Catálogo]
- [ ] CHK018 A regra de cache dos anexos é a mesma na pesquisa (`private`) e no contrato (`private, no-store`)? [Conflict, Research §R5, Contrato api.md §Anexos]
- [ ] CHK019 A indicação de "ideia própria" (`is_mine`) citada na pesquisa está prevista no contrato, com a regra de quem a recebe? [Consistency, Research §R7, Contrato api.md §Schemas]
- [ ] CHK020 As regras de visibilidade do autor são iguais na tabela do ciclo de vida, em FR-060, FR-061 e FR-085 e na matriz do contrato, inclusive após a reabertura da votação? [Consistency, Spec §Ciclo de vida, Contrato api.md §Matriz de visibilidade]

## Qualidade dos Critérios de Aceitação

- [ ] CHK021 SC-006 delimita o que conta como vazamento, tratando os casos de identificação feita pelo próprio autor no título, na descrição, em vídeos ou no conteúdo visível dos anexos? [Measurability, Spec §SC-006, §Edge Cases]
- [ ] CHK022 SC-007 pode ser medido objetivamente quando o texto livre ou os anexos citam nomes de servidores? [Measurability, Spec §SC-007, §FR-017]
- [ ] CHK023 Existe critério mensurável para a eficácia da remoção de metadados, com a lista de campos que devem estar ausentes? [Acceptance Criteria, Spec §FR-028, §SC-006]
- [ ] CHK024 A entrega segura de anexos tem critério de sucesso verificável, como já existe para a recusa de formatos? [Gap, Spec §FR-014, §SC-008]

## Cobertura de Cenários

- [ ] CHK025 Está definido se um ex-membro do Laboratório pode votar em ideias cujo autor conheceu enquanto era membro? [Gap, Spec §FR-036, Constituição §III]
- [ ] CHK026 Está definido se um autor com perfil Gestão pode priorizar a própria ideia e se o registro deve indicar isso, como FR-079 faz para o Laboratório? [Gap, Spec §FR-079, §FR-086]
- [ ] CHK027 Estão especificadas as mudanças de status permitidas em uma ideia ocultada e seu efeito sobre a revelação do autor? [Gap, Spec §FR-061, §FR-071, §FR-074]
- [ ] CHK028 O acesso aos anexos de uma ideia ocultada ou em rascunho, por link direto, está coberto pelos requisitos da spec? [Coverage, Spec §FR-014, §FR-074, Contrato api.md §Anexos]
- [ ] CHK029 Há requisitos para dados pessoais de terceiros ou dados sensíveis publicados em ideias, anexos e comentários, dado que a ideia publicada não pode ser editada? [Gap, Spec §FR-023, §FR-074]
- [ ] CHK030 Está definido o efeito do desligamento de um servidor sobre a sessão ativa e os perfis de Laboratório e Gestão que ele tinha? [Gap, Spec §FR-005, §Edge Cases]

## Casos de Borda, Falhas e Recuperação

- [ ] CHK031 Está definido o resultado quando a remoção de metadados falha ou não é possível (PDF protegido por senha, arquivo corrompido)? [Gap, Exception Flow, Spec §FR-028]
- [ ] CHK032 O efeito da limpeza sobre PDFs assinados digitalmente está previsto, com informação ao autor? [Gap, Edge Case, Spec §FR-028]
- [ ] CHK033 Estão definidas as ações de resposta se a autoria for exposta antes da hora ou dados pessoais chegarem à IA (contenção, registro, comunicação)? [Gap, Recovery, Spec §SC-006, §SC-007]
- [ ] CHK034 Os requisitos tratam a inferência de autoria por dados combinados (lista de avaliadores sem o autor, horários, estilo de comentários) ou registram o risco como aceito? [Coverage, Spec §FR-035, §FR-060, Research §R7]

## Dependências e Premissas

- [ ] CHK035 Estão documentadas e validadas as garantias do serviço interno de IA sobre retenção, uso para treinamento e repasse do conteúdo a provedores externos? [Assumption, Gap, Spec §FR-017, §Assumptions]
- [ ] CHK036 A ausência de antivírus no MVP tem o risco residual descrito e um responsável pela sua aceitação? [Assumption, Spec §Fora do escopo]
- [ ] CHK037 As "normas do TRE-PI" citadas para a retenção estão identificadas por nome ou referência? [Assumption, Ambiguity, Spec §Assumptions]

## Notes

- Marque itens com `[x]` somente depois que a revisão confirmar que o critério de qualidade do requisito foi atendido
- Deixe desmarcados os itens que ainda precisam de esclarecimento, correção ou avaliação de quem revisa
- `/speckit-implement` lê o estado das caixas como portão e não deve alterar as marcações
- `checklists/requirements.md` tem ciclo de vida próprio, mantido por `/speckit-specify` e `/speckit-clarify`
- Registre comentários e achados junto ao item, com links para os documentos relevantes
- `[Conflict]` indica uma possível divergência encontrada na leitura dos documentos; cabe a quem revisa confirmá-la
- Os itens têm numeração sequencial para facilitar a referência
