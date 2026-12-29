# Roteiro de validação: Redesign da Interface do Castanha

**Data**: 2026-12-26 | **Plano**: [plan.md](./plan.md)

Ambiente, usuários e portas são os do [quickstart da spec 001](../001-catalogo-ideias-mvp/quickstart.md).
Referência visual: abra [modelo-g-caju-pomar.html](modelo/modelo-g-caju-pomar.html) no navegador.

## Subir a versão nova

```bash
docker compose up -d --build
docker compose run --rm backend python manage.py migrate
docker compose run --rm backend python manage.py seed_ideas --count 60
```

O frontend é compilado na imagem: depois de cada mudança, rode `docker compose up -d --build frontend`.

## Suítes automáticas

Rodar todas antes de começar a E0, para registrar o ponto de partida, e no fim de cada etapa:

```bash
docker compose run --rm backend pytest
docker compose --profile test build frontend-test
docker compose --profile test run --rm frontend-test
docker compose --profile test run --rm frontend-test npm run lint
docker compose --profile test run --rm frontend-test npm run format:check
docker compose --profile test run --rm e2e
```

**Esperado**: tudo passa. Além disso, nada mudou no backend desde a `main`:

```bash
git diff --stat main -- backend infra     # não mostra nada
```

Só o que é novo desta funcionalidade:

```bash
docker compose --profile test run --rm e2e sh -c \
  "npm ci && npx playwright test --config e2e/playwright.config.ts layout keyboard-mobile"
```

## Conferência por etapa

Para cada tela da etapa ([plan.md](./plan.md#etapas-de-entrega)):

1. Abrir a tela e a do modelo lado a lado, em 1280, 768 e 320 px.
2. Conferir as diferenças da etapa em [diferencas.md](diferencas.md).
3. Percorrer a tela só com o teclado: foco sempre visível e na ordem da tela.
4. O responsável aprova ou aponta o que ajustar.

## Cenários

### 1. Topo (US1, SC-202)

1. Entrar como `lab1` e passar por todos os itens do menu. **Esperado**: cabeçalho e faixa não se movem;
   o item atual tem fundo e sublinhado.
2. Rolar o Catálogo até o fim e abrir uma ideia. **Esperado**: a ideia abre no alto; o menu marca
   "Catálogo".
3. Em 320 px, abrir "Menu" pelo teclado e teclar Esc. **Esperado**: fecha, e o foco volta ao botão.
4. Com o menu aberto, alargar a janela. **Esperado**: um só menu, à vista, sem o botão.
5. Sair e abrir `/`, `/privacidade` e `/acesso-recusado?motivo=dominio` em 320 px. **Esperado**:
   "Entrar" no topo, sem "Menu".

### 2. Encontrar e avaliar (US2)

1. Como `servidor2`, buscar uma palavra e teclar Enter. **Esperado**: a lista só muda ao enviar; o
   endereço reproduz a busca.
2. Abrir uma ideia "Em avaliação" de `servidor1`. **Esperado**: nenhum nome de autor; aviso de sigilo.
3. Escolher 4 estrelas. **Esperado**: um clique; a nota aparece em até 1 segundo, com "1 voto".
4. Numa ideia com PNG, MP4 e PDF, acionar os quadrados. **Esperado**: a imagem e o vídeo abrem na
   janela; o vídeo não toca sozinho; o do PDF não reage nem recebe foco.
5. Abrir um MOV que o navegador não toque. **Esperado**: aviso na janela e "Baixar" disponível.

### 3. Cadastrar (US3)

1. Em "Cadastrar ideia", conferir os três avisos à vista e a caixa da IA marcada.
2. Acionar "Cancelar" sem escrever nada. **Esperado**: vai a "Minhas ideias" sem perguntar.
3. Escrever um título e acionar "Cancelar". **Esperado**: a janela pergunta; "Continuar editando"
   devolve o texto intacto.
4. Salvar, publicar e abrir "Minhas ideias". **Esperado**: confirmação na janela do sistema; a ideia em
   "Publicadas", com "Etapa 1 de 6".
5. Arquivar uma ideia como `lab1` e vê-la como autor. **Esperado**: "Arquivada", sem a barra.

### 4. Curadoria, painel e perfis (US4)

1. Como `lab1`, comparar os botões da Curadoria com os da versão anterior. **Esperado**: os mesmos.
2. Ainda como `lab1`, abrir o Painel. **Esperado**: sem "Priorizar"; "Autor não revelado" só onde a API
   não envia o autor.
3. Dar o perfil Gestão a `gestor1` e priorizar uma ideia pelo Painel.
4. Em 320 px, buscar uma pessoa em Perfis. **Esperado**: sem rolagem para os lados.

### 5. Acessibilidade (US5) — conferência humana

1. Refazer os cenários 1 a 4 só com o teclado, em 1280 e 320 px.
2. Refazer com um leitor de tela (NVDA ou Orca). Na ideia, conferir a ordem de leitura (R206).
3. Ampliar o navegador para 200% em cada tela. **Esperado**: nada cortado, nenhuma rolagem lateral.
4. Ver as telas em tons de cinza. **Esperado**: status, estrelas e item do menu ainda se distinguem.

### 6. Sem internet (FR-206, SC-207)

1. Abrir as ferramentas do navegador, aba Rede, e percorrer as telas. **Esperado**: só pedidos ao
   endereço do Castanha.
2. Bloquear o arquivo `.woff2` e recarregar. **Esperado**: textos legíveis com a letra do sistema.

## Fechamento (E13)

- As 94 linhas de [diferencas.md](diferencas.md) conferidas na aplicação (SC-208).
- Aprovação de cada tela registrada em `docs/validacao-redesign.md` (SC-210).
