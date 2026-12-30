# Contrato das Notificações por E-mail

**Feature**: `001-catalogo-ideias-mvp` | **Data**: 2026-12-17, atualizado em 2026-12-18

Os e-mails são em texto simples, em pt-BR, enviados ao endereço institucional (FR-090). Todos
têm um link absoluto para a ideia (`{APP_BASE_URL}/ideias/{id}`). O envio é feito pelo outbox
`Notification` (research R3).

## Regras gerais

1. Ninguém é notificado sobre a própria ação (FR-043, FR-044; cenário 5 da US3).
2. **Anonimato**: o contexto do *template* para destinatários que não podem ver o autor
   (política R7) **não contém** o objeto autor. Nos e-mails a terceiros sobre ideias
   "Em avaliação" ainda não reveladas, o autor não aparece no assunto, no corpo, no remetente
   nem em cabeçalhos (cenário 4 da US3).
3. O e-mail não traz notas da IA nem a nota individual de votos.
4. O remetente é fixo (`EMAIL_FROM`), nunca o nome do usuário que agiu.
5. Usuários desativados (`is_active=false`) não são notificados (FR-090).

## Catálogo

| Motivo (`reason`) | Destinatário | Gatilho | Conteúdo mínimo |
|-------------------|--------------|---------|-----------------|
| `AI_EVALUATION_READY` | autor | avaliação `DONE` (FR-018) | título da ideia; aviso de que é uma orientação gerada por IA; link |
| `NEW_COMMENT` | autor da ideia | comentário ou resposta na ideia, de outra pessoa (FR-043) | título; nome de quem comentou; trecho (até 300 caracteres); link |
| `NEW_REPLY` | autor do comentário respondido | resposta de outra pessoa (FR-044) | título; nome de quem respondeu; trecho; link |
| `STATUS_CHANGED` | autor da ideia | qualquer `StatusChange` feito por outra pessoa, incluindo reversão (FR-073, FR-088) | título; status anterior → novo; justificativa, se for reversão; link |
| `MANAGEMENT_PRIORITIZED` | cada membro do Laboratório, exceto quem priorizou | priorização feita pela Gestão (FR-073, cenário 7 da US6) | título; "priorizada pela Gestão"; nome de quem priorizou; link (o autor já está revelado nesse momento) |
| `CONTENT_HIDDEN` | autor do conteúdo oculto | ocultação de ideia ou comentário (FR-074) | o que foi ocultado; justificativa; link para a ideia |

Quando a mesma pessoa recebe `NEW_COMMENT` e `NEW_REPLY` pelo mesmo comentário (o autor da
ideia respondido em seu próprio comentário), ela recebe só `NEW_REPLY`.

## Garantias de entrega

- A notificação é gravada na mesma transação do evento. O envio é feito depois do commit.
- Os *retries* são exponenciais. Um *job* a cada minuto reenvia as `PENDING` com mais de 1
  minuto e as `FAILED` com `attempts < EMAIL_MAX_ATTEMPTS`.
- A indisponibilidade do SMTP nunca bloqueia uma ação do usuário (FR-091).

## Retenção

- O registro de cada e-mail, inclusive o texto, é apagado por um *job* diário
  `EMAIL_RETENTION_DAYS` dias (padrão 90) após o envio ou, se nunca foi entregue, após a criação
  (FR-094).
- Antes disso, "Eliminar dados pessoais" apaga todos os e-mails destinados à pessoa (FR-102), e "Liberar
  e-mail" apaga os ainda não enviados a ela (FR-110).

Alterações feitas no admin não geram e-mails (research R11). Isso inclui criar, reativar ou excluir uma versão
do prompt da IA: os outros membros do Laboratório não são avisados (FR-315 da
[spec 003](../../003-admin-prompt-ia/spec.md)).
