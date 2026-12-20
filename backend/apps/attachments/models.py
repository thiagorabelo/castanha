import uuid

from django.db import models
from django.db.models import Q


class Attachment(models.Model):
    """A verified and, except for videos, cleaned file (FR-012, FR-028).

    Never serialize `original_name` directly: see `can_see_original_filename`.
    """

    class Kind(models.TextChoices):
        PDF = "PDF", "PDF"
        IMAGE = "IMAGE", "Imagem"
        VIDEO = "VIDEO", "Vídeo"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idea = models.ForeignKey(
        "ideas.Idea", models.CASCADE, related_name="attachments", verbose_name="ideia"
    )
    storage_key = models.CharField(
        verbose_name="chave no armazenamento", max_length=64, unique=True
    )
    original_name = models.CharField(verbose_name="nome original", max_length=255)
    display_name = models.CharField(verbose_name="nome exibido", max_length=64)
    mime_type = models.CharField(verbose_name="tipo", max_length=100)
    kind = models.CharField(verbose_name="espécie", max_length=5, choices=Kind)
    size_bytes = models.BigIntegerField(verbose_name="tamanho (bytes)")
    metadata_stripped = models.BooleanField(verbose_name="metadados removidos")
    created_at = models.DateTimeField(verbose_name="enviado em", auto_now_add=True)

    class Meta:
        verbose_name = "anexo"
        verbose_name_plural = "anexos"
        ordering = ["created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(metadata_stripped=True) | Q(kind="VIDEO"),
                name="attachment_stripped_unless_video",
            ),
        ]

    def __str__(self):
        return f"Attachment {self.pk}"
