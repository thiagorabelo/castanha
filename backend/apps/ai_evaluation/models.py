import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

SCORES = ("cost_score", "feasibility_score", "execution_score")


class PromptVersion(models.Model):
    """The editable part of the prompt. Only `is_active` changes, and only by the services."""

    FIRST = 1  # the original text; it can never be deleted, so it is the lock of every change

    # Given by the database and never reused, so it identifies a version even after a deletion.
    number = models.BigAutoField(verbose_name="número", primary_key=True)
    text = models.TextField(verbose_name="texto")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        models.PROTECT,
        related_name="+",
        verbose_name="autor",
        null=True,  # only version 1, created by the system
        blank=True,
    )
    created_at = models.DateTimeField(verbose_name="criada em", default=timezone.now)
    is_active = models.BooleanField(verbose_name="ativa", default=False)

    class Meta:
        verbose_name = "versão do prompt"
        verbose_name_plural = "versões do prompt"
        constraints = [
            models.UniqueConstraint(
                fields=["is_active"], condition=Q(is_active=True), name="promptversion_one_active"
            ),
        ]

    def __str__(self):
        """Copied to the admin log: neither the author nor the text."""
        return f"Versão {self.number} do prompt"

    @property
    def is_deletable(self):
        return not self.is_active and self.number != self.FIRST


class AIEvaluation(models.Model):
    """One request to the AI about one version of an idea (states in data-model.md)."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pendente"
        RUNNING = "RUNNING", "Em andamento"
        DONE = "DONE", "Concluída"
        FAILED = "FAILED", "Falhou"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idea = models.ForeignKey(
        "ideas.Idea", models.CASCADE, related_name="ai_evaluations", verbose_name="ideia"
    )
    status = models.CharField(
        verbose_name="situação", max_length=7, choices=Status, default=Status.PENDING
    )
    evaluated_version = models.PositiveIntegerField(verbose_name="versão avaliada")
    cost_score = models.PositiveSmallIntegerField(
        verbose_name="nota de custo", null=True, blank=True
    )
    feasibility_score = models.PositiveSmallIntegerField(
        verbose_name="nota de viabilidade", null=True, blank=True
    )
    execution_score = models.PositiveSmallIntegerField(
        verbose_name="nota de execução", null=True, blank=True
    )
    suggestions = models.TextField(verbose_name="sugestões", blank=True, default="")
    skipped_attachments = models.JSONField(
        verbose_name="anexos não considerados", default=list, blank=True
    )
    model_name = models.CharField(verbose_name="modelo", max_length=255, blank=True, default="")
    # The one of the last attempt; empty before the first one or if the version was deleted.
    prompt_version = models.ForeignKey(
        PromptVersion,
        models.SET_NULL,
        related_name="evaluations",
        verbose_name="versão do prompt",
        null=True,
        blank=True,
    )
    # Internal code; the author only sees that it failed.
    failure_reason = models.CharField(  # noqa: DJ001
        verbose_name="motivo da falha", max_length=50, null=True, blank=True
    )
    attempts = models.PositiveSmallIntegerField(verbose_name="tentativas", default=0)
    timeout_cycles = models.PositiveSmallIntegerField(
        verbose_name="ciclos de tempo esgotado", default=0
    )
    queued_at = models.DateTimeField(verbose_name="na fila desde", default=timezone.now)
    requested_at = models.DateTimeField(verbose_name="pedida em", default=timezone.now)
    started_at = models.DateTimeField(verbose_name="iniciada em", null=True, blank=True)
    completed_at = models.DateTimeField(verbose_name="concluída em", null=True, blank=True)

    class Meta:
        verbose_name = "avaliação da IA"
        verbose_name_plural = "avaliações da IA"
        constraints = [
            models.UniqueConstraint(
                fields=["idea"],
                condition=Q(status__in=["PENDING", "RUNNING"]),
                name="aievaluation_one_in_progress",
            ),
            models.CheckConstraint(
                condition=~Q(status="DONE")
                | Q(
                    **{f"{name}__isnull": False for name in SCORES},
                    suggestions__regex=r"\S",
                ),
                name="aievaluation_done_is_complete",
            ),
            *(
                models.CheckConstraint(
                    condition=Q(**{f"{name}__isnull": True}) | Q(**{f"{name}__range": (0, 5)}),
                    name=f"aievaluation_{name}_range",
                )
                for name in SCORES
            ),
        ]

    def __str__(self):
        return f"AIEvaluation {self.pk}"

    @property
    def outdated(self):
        """The content changed after the request (FR-020)."""
        return self.evaluated_version < self.idea.content_version
