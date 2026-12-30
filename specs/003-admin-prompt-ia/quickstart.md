# Quickstart: validação da 003

Ambiente e usuários são os do [quickstart da 001](../001-catalogo-ideias-mvp/quickstart.md). Regras em
[contracts/admin.md](./contracts/admin.md).

## Preparo

```bash
docker compose stop worker-ai
docker compose build
docker compose run --rm backend python manage.py migrate
docker compose up -d
```

`EMERGENCY_ADMIN_USERS` pode ser retirada do `.env`; se ficar, não tem efeito.

## Testes automatizados

```bash
docker compose run --rm backend pytest --create-db      # a primeira vez, por causa da migração
docker compose run --rm backend pytest tests/anonymity
docker compose --profile test run --rm frontend-test
docker compose --profile test run --rm e2e
```

## Cenários manuais

### 1. Acesso (US1; SC-301)

1. Sem sessão, abra `/admin/`: vai ao login institucional.
2. Como `servidor1`, `gestor1` e `ti1`: 403.
3. Como `lab1`: entra. O título é "Admin" e não há faixa de aviso.
4. Como `ti1`, abra uma ideia de outra pessoa em votação: pode votar e não vê o autor.

### 2. Votos (FR-303, FR-326)

1. Como `lab1`, publique uma ideia e receba um voto de `servidor1`.
2. No admin, altere e depois apague esse voto. A média e a contagem acompanham, e o registro mostra as
   duas alterações.
3. Na página da ideia, `lab1` vê só a média e a contagem.

### 3. Laboratório sem membro ativo (FR-306)

1. Com `lab1` como único membro ativo, desative no admin o próprio cadastro. O pedido seguinte leva ao
   login, e a entrada é recusada.
2. Ponha `servidor1@tre-pi.example` em `LAB_INITIAL_MEMBERS` e recrie o `backend`.
3. Entre como `servidor1`: recebe o perfil e abre o admin. Em "Registros de perfis", a concessão aparece
   feita por "Sistema".
4. Reative `lab1` e desfaça as mudanças.

### 4. Prompt (US2; SC-303 a SC-306, SC-308)

1. Como `lab1`, abra "Versões do prompt": a nº 1 está ativa, com autor "Sistema".
2. Abra a edição. Escreva um título e uma lista: a formatação aparece. Só com o
   teclado, use o botão Negrito e saia do campo com Tab.
3. Na aba de rede do navegador, confira que não há pedido a outro endereço.
4. Salve: a nº 2 fica ativa, com seu nome. Peça uma avaliação e confira a nº 2 nela.
5. Reative a nº 1, peça outra avaliação e confira a nº 1. O registro mostra as duas mudanças.
6. Salve sem mudar o texto, com o campo vazio e com mais de 10.000 caracteres: nada é criado e o texto
   permanece.

### 5. Edição simultânea (FR-321)

1. Abra a edição em duas janelas. Salve um texto na primeira.
2. Salve outro na segunda: aparece o aviso, com o seu texto mantido. Salve de novo: agora é criada.

### 6. Textos (US3)

1. Provoque `cadastro` e `desativado`: a tela cita o "Laboratório de Inovação Cajuína LAB".
2. Provoque `falha`: a tela manda tentar de novo ou procurar a TI.
3. Leia a página de privacidade e o cadastro de ideia.

### 7. Nome antigo (SC-307)

```bash
git grep -niE "painel de emerg|emergency.?(admin|panel|access|client|warning)" -- \
  . ':!docs/adr' ':!docs/validacao-*' ':!specs/003-admin-prompt-ia' ':!specs/*/tasks.md' \
  ':!specs/*/plan.md' ':!specs/*/research.md' ':!specs/*/checklists' ':!specs/*/modelo' \
  ':!specs/*/diferencas.md'
```

Só podem aparecer as sessões datadas de Clarifications da spec 001.

## Testar um prompt novo antes da produção (FR-323)

O roteiro completo, com critérios de qualidade, é o cenário 10 do quickstart da 001. Esta funcionalidade
acrescenta a ele:

1. Num ambiente **fora da produção**, ligado ao LiteLLM do TRE, salve o prompt novo no admin.
2. Rode o cenário 10 com **ideias fictícias**.
3. Registre a data, o modelo, o número da versão, o resultado de cada passo e quem avaliou.
4. Se aprovado, copie o texto à mão para o admin da produção e salve. O número pode ser outro lá: anote-o.
5. Peça uma avaliação em produção e confira a versão. Se piorar, reative a anterior.
