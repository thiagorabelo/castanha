import uuid

from django.conf import settings
from django.db import models


class Notification(models.Model):
    """E-mail outbox: written in the transaction of the event, sent afterwards (research R3)."""

    class Reason(models.TextChoices):
        AI_EVALUATION_READY = "AI_EVALUATION_READY", "Avaliação da IA pronta"
        NEW_COMMENT = "NEW_COMMENT", "Novo comentário"
        NEW_REPLY = "NEW_REPLY", "Nova resposta"
        STATUS_CHANGED = "STATUS_CHANGED", "Mudança de status"
        MANAGEMENT_PRIORITIZED = "MANAGEMENT_PRIORITIZED", "Priorizada pela Gestão"
        CONTENT_HIDDEN = "CONTENT_HIDDEN", "Conteúdo ocultado"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pendente"
        SENT = "SENT", "Enviado"
        FAILED = "FAILED", "Falhou"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, related_name="notifications"
    )
    reason = models.CharField(max_length=30, choices=Reason)
    idea = models.ForeignKey("ideas.Idea", models.CASCADE, related_name="notifications")
    subject = models.CharField(max_length=200)
    body_text = models.TextField()
    status = models.CharField(max_length=7, choices=Status, default=Status.PENDING)
    attempts = models.PositiveSmallIntegerField(default=0)
    # Only the type of the error: the message may quote the address.
    last_error = models.TextField(null=True, blank=True)  # noqa: DJ001 - null = no error
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Notification {self.pk}"
