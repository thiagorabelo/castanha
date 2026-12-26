# Modelo de dados: Redesign da Interface do Castanha

**Data**: 2026-12-26 | **Plano**: [plan.md](./plan.md)

Nada é persistido: não há entidade, migração, campo ou rota nova. Os dados vêm dos tipos de
[api.types.ts](../../frontend/src/app/core/api.types.ts), que não mudam. Este documento registra só o
que as telas **derivam** desses dados.

## Seção do menu

| Valor | Telas |
|-------|-------|
| `/ideias` | Catálogo; ideia publicada |
| `/minhas-ideias` | Minhas ideias; Cadastrar ideia; Editar rascunho; rascunho |
| `/painel` | Painel da Gestão |
| `/perfis` | Perfis |
| nenhuma | Início, Privacidade, Sair, Acesso recusado, Página restrita, Página não encontrada |

Na página `ideias/:id`, a seção fica vazia até a ideia chegar. Depois, `DRAFT` leva a `/minhas-ideias`,
e qualquer outro status, a `/ideias`. Se a ideia não for encontrada, vale `/ideias`.

## Caminho de navegação

Lista de pares (texto, endereço), sempre começando por "Início", mais o texto da tela atual, sem link.
Os caminhos de cada tela estão em [contracts/ui.md](contracts/ui.md#topo-de-cada-tela).

## Etapa do ciclo de vida (D-67, D-68)

| `status` | Etapa |
|----------|-------|
| `IN_REVIEW` | 1 de 6 |
| `REVIEW_CLOSED` | 2 de 6 |
| `SENT_TO_MANAGEMENT` | 3 de 6 |
| `PRIORITIZED` | 4 de 6 |
| `IN_EXECUTION` | 5 de 6 |
| `IMPLEMENTED` | 6 de 6 |
| `ARCHIVED`, `DRAFT` | sem barra |

A etapa vem só do status atual. Uma ideia que pulou etapas mostra a posição do status em que está.

## Nota e votos

| Entrada | Selo visível | Leitor de tela |
|---------|--------------|----------------|
| `average` nulo | "Sem avaliações" | "Sem avaliações" |
| `average` 4.7, `vote_count` 132 | "4,7" e "132 votos" | "Nota 4,7 de 5" e "132 votos" |
| `vote_count` 1 | "1 voto" | "1 voto" |
| `vote_count` 1202 | "1.202 votos" | "1.202 votos" |

## Tamanho do anexo (D-30)

- Abaixo de 1000 KB: número inteiro de KB, no mínimo 1. Exemplo: "822 KB".
- A partir daí: MB com até uma casa decimal. Exemplo: "1,2 MB".

## Barra de "Ideias por status" (D-47, D-69)

Largura = quantidade do status ÷ soma de todos os status recebidos. Com soma zero, todas as barras
ficam vazias. A soma é o "N" de "no total de N ideias publicadas e não ocultadas".

## "Minhas ideias" (D-45, D-84)

| Seção | Conteúdo | Aparece quando |
|-------|----------|----------------|
| Rascunhos | `status` igual a `DRAFT` | há ao menos um |
| Publicadas | os demais | há ao menos uma |

A ordem dentro de cada seção é a recebida da API. "Mostrando as N mais recentes, de M." usa o total da
API e vale para as duas seções juntas.

## Alterações não salvas no cadastro (D-59)

Há o que perder se **qualquer** condição valer:

- título ou descrição diferente do último texto salvo (vazio, numa ideia nova);
- ao menos um arquivo escolhido e ainda não enviado.

Quando o texto é salvo e o envio de um arquivo falha, o texto salvo passa a ser a nova referência, e só
o arquivo conta. A caixa da IA não conta: não é conteúdo escrito.

```text
"Cancelar" ─ nada a perder ─────────────► Minhas ideias
           └ há o que perder ─► janela ─┬ "Descartar" ──────────► Minhas ideias
                                        └ "Continuar editando" ─► formulário intacto
```

Durante um salvamento, "Cancelar" não age, como o botão "Salvar rascunho".

## Janela de anexo (D-28, D-90)

| `kind` | Quadrado | Janela |
|--------|----------|--------|
| `IMAGE` | botão com a imagem recortada | imagem inteira |
| `VIDEO` | botão com o tipo (MP4, WEBM, MOV) | vídeo com controles, parado |
| `PDF` | "PDF", sem ação nem foco | não há |

Estados da janela: conteúdo à vista → aviso de falha, se o navegador não conseguir mostrá-lo. "Baixar" e
"Fechar" existem nos dois.
