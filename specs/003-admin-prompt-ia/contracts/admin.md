# Contrato: Admin, prompt e mudanças na API

## Acesso a `/admin/`

| Quem | Resposta |
|------|----------|
| Sem sessão | redireciona ao login institucional e volta ao endereço pedido |
| Ativo com perfil Laboratório, com ou sem Gestão | `200` |
| Servidor, Gestão ou TI sem o perfil Laboratório | `403` |
| Perdeu o perfil com o admin aberto | `403` no pedido seguinte |
| Foi desativado com o admin aberto | tratado como sem sessão no pedido seguinte |

O pedido seguinte pode ser o envio de um formulário já aberto: a resposta é a mesma e nada é salvo.

- Título: "Admin". Título da aba: "… | Admin — Castanha". Sem faixa de aviso fixa.
- "Sair" continua levando a `/sair`.
- As proteções de FR-305 não mudam.
- "Votos" e "Registros de perfis" vêm do mais recente para o mais antigo.

## Prompt da IA (`/admin/ai_evaluation/promptversion/`)

| Endereço | Comportamento |
|----------|---------------|
| lista | número, autor ("Sistema" se vazio), data e ativa; da mais nova para a mais antiga |
| `add/` | "Editar o prompt da IA": texto da versão ativa já preenchido |
| `<número>/change/` | versão somente leitura |
| `<número>/delete/` | confirmação do próprio admin e exclusão; `403` para a versão ativa e para a nº 1 |

A lista não oferece exclusão em lote. Na lista de avaliações, a coluna da versão mostra "—" quando ela foi
excluída ou quando a avaliação nunca começou.

**Tela de edição**, nesta ordem:

1. Lembretes de FR-322: o texto vai ao serviço de IA; não pode conter dados de pessoas; deve ser testado
   fora da produção.
2. Campo "Texto do prompt", com ajuda sobre a sintaxe Markdown e o limite de 10.000 caracteres.
3. "Parte fixa (não editável)": o texto completo e a explicação de que é enviada sempre, depois do texto
   acima.
4. Um só botão de envio: "Salvar".

**Ação da lista**: "Reativar versão". Com zero ou mais de uma versão marcada, nada muda e uma mensagem
explica.

**Mensagens de recusa**

| Caso | Mensagem |
|------|----------|
| Vazio | "Escreva o texto do prompt." |
| Longo demais | "O texto tem N caracteres. O limite é 10.000." |
| Versão ativa mudou | "A versão ativa mudou para a nº N enquanto você editava. Confira essa versão. Se quiser substituí-la pelo seu texto, salve de novo." |
| Sem mudança | "O texto é igual ao da versão ativa (nº N). Nenhuma versão foi criada." |
| Exclusão recusada pelo banco | "Uma avaliação começou a usar esta versão agora. Tente excluir de novo." Volta à lista, sem excluir nem registrar |

**Editor**

- Nenhum pedido a outro endereço, com qualquer texto, inclusive com imagens em Markdown.
- Barra "Formatação", com ícones servidos pela aplicação: Negrito, Itálico, Título, Citação, Lista, Lista
  numerada, Desfazer e Refazer. Cada botão tem nome para leitor de tela e funciona com Tab e Enter.
- Tab passa pelos botões, entra no campo e sai dele; Shift+Tab volta.
- Sem JavaScript, ou se o script falhar, o campo simples aparece e salva normalmente. Sem o CSS ou sem a
  fonte de ícones, o texto continua editável e os botões mantêm o nome e a função.
- Sem erros do axe nos temas claro e escuro.
- Em 320 px, o campo e a barra não têm rolagem lateral; os botões têm ao menos 44 × 44 px e quebram de
  linha.

## Mensagem enviada à IA

`<texto da versão ativa>` + linha em branco + `<parte fixa>`, sem substituir variáveis. O resto do
[contrato da 001](../../001-catalogo-ideias-mvp/contracts/ai-evaluation.md) não muda: a IA recebe só título,
descrição e anexos.

## API `/api/v1`

| Item | Mudança |
|------|---------|
| `vote_block_reason` | sai o valor `EMERGENCY_ADMIN` |
| `PUT /ideas/{id}/vote` | sai o erro `403 emergency_admin_cannot_vote` |
| Rotas | nenhuma nova nem removida |
| `AIEvaluationOut` | nenhuma mudança; a versão do prompt não é exposta |

## Textos do frontend

| Tela | Texto |
|------|-------|
| Acesso recusado, `cadastro` | Procurar o Laboratório de Inovação Cajuína LAB, que pode liberar o e-mail |
| Acesso recusado, `desativado` | Procurar o Laboratório de Inovação Cajuína LAB para reativar o cadastro |
| Acesso recusado, `falha` | Sem mudança: tentar de novo ou procurar a TI |
| Cadastro de ideia | Durante a votação, só o Laboratório vê o autor; sem citar a TI nem o admin |
| Privacidade, "Como você entra" | Só o Laboratório vê, pelo Castanha, as recusas de acesso e as trocas de e-mail; é ele que desativa acessos |
| Privacidade, "Quais dados são tratados" | Em "Perfis e decisões", inclui quem criou, reativou ou excluiu uma versão do prompt da IA |
| Privacidade, "Quem vê cada dado" | Uma só exceção: o Laboratório vê o autor durante a votação e, no admin, pode ver e corrigir votos com as notas. Só ele vê quem mudou o prompt |
| Privacidade, "Prazos" | Sem mudança: o registro do prompt segue o prazo dos registros de decisões |
| Privacidade, "Seus direitos" | O encarregado decide; o Laboratório elimina os dados e libera e-mails no Castanha |

A página não cita o acesso da TI, nem o do admin antigo nem o técnico à infraestrutura (decisão da spec).

Os textos não trazem e-mail nem telefone do Laboratório.
