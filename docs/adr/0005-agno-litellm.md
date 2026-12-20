# 0005 — Agno como camada de acesso à IA, ligado só ao LiteLLM

- **Situação**: aceita
- **Data**: 2026-12-17, atualizada em 2026-12-18 (classe `OpenAILike`)
- **Referências**: Princípios II e V da constituição; FR-015 a FR-020, FR-027, FR-105, SC-003,
  SC-004, SC-007; research R4

## Contexto

O autor pode pedir uma orientação da IA (notas de custo, viabilidade e execução, e sugestões). A
constituição só permite acessar modelos pelo LiteLLM interno do TRE, que repassa o conteúdo a um
provedor externo. A IA nunca pode bloquear o cadastro nem receber dados pessoais acrescentados pelo
sistema. Há interesse em colaborar com outros tribunais, que podem usar outros modelos.

## Decisão

- **Agno** é a camada de acesso ao modelo, usada de forma mínima: um `Agent` novo por avaliação, sem
  *tools*, memória, sessões, base de conhecimento, *teams*, AgentOS nem telemetria
  (`AGNO_TELEMETRY=false` e `telemetry=False`).
- O modelo é `OpenAILike` com `base_url=LITELLM_BASE_URL`, `api_key=LITELLM_API_KEY` e
  `id=AI_MODEL`, sempre passados explicitamente. (`agno.models.litellm` exigiria a biblioteca
  `litellm`, recusada abaixo.) `OPENAI_API_KEY` não é definida nos contêineres.
- `backend/apps/ai_evaluation/client.py` é o único lugar que usa o Agno. Ele recebe só o resultado
  de `build_ai_payload(idea)`: título, descrição e anexos (texto de PDF; imagem só com
  `AI_SUPPORTS_VISION=true`; vídeo nunca).
- Saída estruturada validada por Pydantic (notas inteiras de 0 a 5, sugestões não vazias). Qualquer
  desvio vira `FAILED`.
- A avaliação é assíncrona, numa fila Celery própria (`ai`). O Celery é o único dono das novas
  tentativas e da recuperação de avaliações paradas. `AI_ENABLED=false` deixa os pedidos pendentes
  sem enviar nada.

## Consequências

- Trocar de modelo ou de provedor por trás do LiteLLM é só configuração.
- Um teste de contrato inspeciona o que chega ao `ai-stub` e garante que não há nome, e-mail, `sub`,
  votos nem comentários (SC-007).
- O Agno é uma dependência maior que um cliente HTTP; isso é aceito pela portabilidade e
  compensado pelo uso mínimo.
- A qualidade das respostas do modelo real só é conferida à mão (quickstart, cenário 10), antes de
  ligar a IA em produção.

## Alternativas consideradas

- **Cliente `openai` direto**: mais leve, mas sem a portabilidade de modelo pretendida.
- **Biblioteca `litellm` no backend**: chamaria provedores diretamente, contra a constituição.
- **LangChain e similares**: mais pesados, com recursos que não seriam usados.
- **Novas tentativas também no Agno**: duas camadas de *retry* se multiplicariam; fica só o Celery.
