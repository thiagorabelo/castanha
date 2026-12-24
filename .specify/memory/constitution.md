# Constituição do Catálogo de Inovação do TRE-PI

O Catálogo de Inovação é uma plataforma interna do TRE-PI. Nela, servidores cadastram ideias de
inovação (título, descrição e anexos). Cada ideia recebe uma avaliação inicial feita por IA. Em
seguida, a comunidade avalia e comenta. As ideias mais bem avaliadas são levadas à gestão e à
presidência.

## Princípios Fundamentais

### I. Desenvolvimento Guiado por Testes (INEGOCIÁVEL)

- Todo código de produção DEVE nascer de um teste que falhou antes.
- O ciclo vermelho-verde-refatora DEVE ser seguido: escrever o teste, vê-lo falhar, implementar
  o mínimo para passar e então refatorar.
- Nenhuma funcionalidade é considerada pronta sem testes automatizados passando.
- Correções de defeitos DEVEM começar por um teste que reproduz o defeito.

**Justificativa**: os testes são a especificação executável do sistema. Eles permitem que outro
mantenedor altere o código com segurança.

### II. A IA Apenas Orienta

- A avaliação por IA produz notas de 0 a 5 em três critérios — custo, viabilidade técnica e
  execução — e sugestões de melhoria.
- Essa avaliação é apenas consultiva. A IA NUNCA DEVE bloquear, ocultar, rejeitar ou reordenar
  ideias por conta própria.
- Falhas, lentidão ou indisponibilidade da IA NÃO DEVEM impedir o cadastro de uma ideia. A ideia
  é salva primeiro; a avaliação por IA acontece depois e pode ser refeita.
- A interface DEVE deixar claro que a avaliação foi gerada por IA e é apenas uma orientação.

**Justificativa**: a decisão sobre o valor de uma ideia cabe às pessoas. A IA ajuda o autor a
melhorar a proposta, mas não pode virar um filtro opaco.

### III. Avaliação Imparcial

- Durante a avaliação pela comunidade, a identidade do autor da ideia NÃO DEVE ser exibida em
  nenhuma tela, resposta de API ou notificação acessível a outros usuários, inclusive aos que têm
  o perfil Gestão.
- Há somente duas exceções:
  - membros do Laboratório de Inovação PODEM ver a identidade do autor durante a avaliação, para
    apoiar a curadoria;
  - pessoas da TI autorizadas PODEM vê-la no painel de emergência, que DEVE ser usado só para
    modificações nos dados não previstas nas demais telas. O acesso DEVE ser restrito a pessoas
    definidas por configuração e autenticadas com a conta institucional. Os perfis Laboratório e
    Gestão não dão acesso ao painel. Cada alteração feita nele DEVE ser registrada (quem, o quê,
    quando).
- Quem vê o autor por uma dessas exceções NÃO DEVE divulgá-lo pelo sistema a outros usuários.
- O autor é revelado na primeira vez em que a avaliação é encerrada, inclusive quando a ideia é
  levada à gestão ou priorizada. Uma vez revelado, o autor DEVE permanecer visível, mesmo que a
  votação seja reaberta.
- Quem avalia e quem comenta é identificado pelo nome.

**Justificativa**: a ideia deve ser julgada pelo conteúdo, não por quem a propôs. Identificar
avaliadores e comentaristas mantém a discussão responsável. O Laboratório precisa saber quem é
o autor para fazer a curadoria e não vota as ideias. Por isso a exceção não compromete a
imparcialidade da comunidade nem a da Gestão. A TI precisa ver os dados reais para corrigir
situações imprevistas; o acesso restrito e o registro das alterações limitam esse risco. Ocultar de
novo um autor já revelado não restauraria o anonimato e só criaria uma falsa sensação de sigilo.

### IV. Pouco Atrito e Acessibilidade

- A participação é voluntária. Cadastrar e avaliar uma ideia DEVE ser simples e rápido.
- Avaliar uma ideia DEVE exigir um único clique.
- Toda tela nova DEVE justificar, na especificação, cada campo ou passo extra que pede ao usuário.
- A interface DEVE seguir o eMAG (Modelo de Acessibilidade em Governo Eletrônico).

**Justificativa**: cada campo a mais reduz a participação. A acessibilidade é obrigação de um
órgão público e garante que todos os servidores possam participar.

### V. Segurança e LGPD desde o Início

- Coletar e armazenar apenas os dados pessoais estritamente necessários.
  - Dados que o provedor de login institucional envia por padrão, que o sistema não pode recusar
    sem fugir da configuração comum aos demais sistemas do tribunal, PODEM ser guardados somente
    enquanto uma necessidade técnica exigir, e nunca DEVEM ser copiados para o cadastro, usados,
    exibidos, enviados a outro serviço ou escritos em logs. A decisão DEVE ficar registrada em ADR,
    com o impacto na proteção de dados, e a página de privacidade DEVE informá-la.
- A IA DEVE receber apenas título, descrição e anexos da ideia. Dados do autor ou de outros
  servidores NUNCA DEVEM ser enviados a ela.
- Anexos são tratados como conteúdo não confiável:
  - aceitar apenas PDF, imagens e vídeo; HTML NÃO é aceito;
  - validar o tipo pelo conteúdo do arquivo, não pela extensão ou pelo tipo declarado;
  - limitar o tamanho de cada arquivo;
  - NUNCA servir conteúdo executável inline;
  - entregar arquivos com cabeçalhos seguros (por exemplo, `Content-Disposition`,
    `X-Content-Type-Options: nosniff` e `Content-Security-Policy` restritiva).

**Justificativa**: a plataforma lida com dados de servidores e recebe arquivos enviados por
usuários. Proteção de dados e segurança não podem ser adicionadas depois.

### VI. Simplicidade e Manutenibilidade

- O projeto começa com um único mantenedor, mas outros DEVEM conseguir assumi-lo.
- Preferir soluções simples e os padrões do próprio framework (YAGNI — não construir o que ainda
  não é necessário).
- O código DEVE ser legível. O README DEVE ser mantido atualizado.
- Decisões relevantes de arquitetura DEVEM ser registradas.
- Toda complexidade extra (nova dependência, novo serviço, nova camada) DEVE ser justificada no
  plano da funcionalidade.

**Justificativa**: um sistema simples e documentado sobrevive à troca de mantenedores.

## Restrições Técnicas

- **Backend**: Python 3.14+, Django >= 5.2.8, Django Ninja 1.8.0, PostgreSQL 18 com Psycopg 3.
- **Tarefas assíncronas**: Celery com Redis, somente quando houver tarefa assíncrona real (por
  exemplo, chamada à IA ou envio de e-mail).
- **Armazenamento de arquivos**: anexos ficam em object storage compatível com S3. Usar
  `pgsty/silo` como substituto do MinIO (https://silo.pgsty.com/) e `pgsty/mc` como cliente,
  ambas as imagens na tag `RELEASE.2026-12-16T00-00-00Z`.
- **Frontend**: Angular (última versão LTS) e Tailwind CSS.
- **Autenticação**: exclusivamente via OIDC com a conta institucional, pelo Keycloak 24.0.4
  (realm TRE-PI), o único provedor de login, restrito aos domínios institucionais configurados.
  NÃO há cadastro local de usuários. Usar outro provedor exige emenda a esta constituição
  (ADR 0007).
- **IA**: acesso a modelos somente pela API interna do LiteLLM do TRE. NUNCA chamar provedores
  externos diretamente. O modelo usado DEVE ser configurável.
- **Desenvolvimento e testes**: o ambiente local e a execução dos testes DEVEM usar Docker
  Compose, com todos os serviços (aplicação, banco, Redis, object storage) em contêineres.
- **Implantação**: o alvo futuro é o OpenShift. Desde já, a aplicação DEVE rodar em
  contêineres, com configuração por variáveis de ambiente, sem depender de nada exclusivo do
  Docker Compose. A forma do deploy em OpenShift será definida perto da primeira implantação
  e registrada em emenda desta constituição. Até lá, planos NÃO DEVEM detalhar esse deploy
  (Princípio VI).
- **Idioma**: interface e documentação em português do Brasil; código (nomes e comentários) em
  inglês.

## Fluxo de Desenvolvimento e Portões de Qualidade

- Cada funcionalidade segue o fluxo do Spec Kit: especificação → plano → tarefas →
  implementação.
- O plano de cada funcionalidade DEVE conter uma verificação de conformidade com os Princípios
  I a VI e com as Restrições Técnicas. Desvios DEVEM ser justificados por escrito.
- Nas tarefas, os testes DEVEM vir antes da implementação correspondente (Princípio I).
- Uma mudança só pode ser integrada com todos os testes passando.
- Toda revisão de código DEVE verificar, no mínimo:
  - anonimato do autor durante a avaliação, incluindo as exceções restritas ao Laboratório e
    ao painel de emergência da TI (com acesso por configuração e registro das alterações) e a
    permanência da revelação após reabertura (Princípio III);
  - dados enviados à IA e tratamento de anexos (Princípio V);
  - acessibilidade das telas novas ou alteradas (Princípio IV).

## Governança

- Esta constituição prevalece sobre quaisquer outras práticas do projeto.
- Toda mudança nesta constituição DEVE ser documentada, com a versão atualizada e a data da
  alteração.
- Versionamento semântico:
  - **MAJOR**: remoção ou redefinição incompatível de princípios ou regras de governança;
  - **MINOR**: novo princípio ou seção, ou ampliação material de orientação;
  - **PATCH**: esclarecimentos, ajustes de redação e correções sem mudança de significado.
- Planos e revisões DEVEM verificar a conformidade com estes princípios.
- Qualquer complexidade extra DEVE ser justificada.

**Version**: 1.6.0 | **Ratified**: 2026-12-16 | **Last Amended**: 2026-12-22
