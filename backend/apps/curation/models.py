import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q


class ModerationActionQuerySet(models.QuerySet):
    def update(self, **kwargs):
        if kwargs.keys() - {"justification"}:
            raise ValueError("ModerationAction is permanent; only the justification can be edited")
        return super().update(**kwargs)

    def delete(self):
        raise ValueError("ModerationAction is permanent")


class ModerationAction(models.Model):
    """Permanent record of hiding or restoring content. Only `justification` can be corrected.

    Always a human action of the Laboratório (FR-076).
    """

    class Action(models.TextChoices):
        HIDE = "HIDE", "Ocultação"
        RESTORE = "RESTORE", "Restauração"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Published ideas and comments are never deleted (FR-089), so neither is their record.
    target_idea = models.ForeignKey(
        "ideas.Idea",
        models.PROTECT,
        null=True,
        blank=True,
        related_name="moderation_actions",
        verbose_name="ideia",
    )
    target_comment = models.ForeignKey(
        "community.Comment",
        models.PROTECT,
        null=True,
        blank=True,
        related_name="moderation_actions",
        verbose_name="comentário",
    )
    action = models.CharField(verbose_name="ação", max_length=7, choices=Action)
    justification = models.TextField(  # noqa: DJ001 - null = not given
        verbose_name="justificativa", null=True, blank=True
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, related_name="+", verbose_name="feito por"
    )
    # Author of the content or of the idea (FR-079).
    actor_is_author = models.BooleanField(verbose_name="feito pelo autor")
    created_at = models.DateTimeField(verbose_name="data", auto_now_add=True)

    objects = ModerationActionQuerySet.as_manager()

    class Meta:
        verbose_name = "ação de moderação"
        verbose_name_plural = "ações de moderação"
        constraints = [
            models.CheckConstraint(
                condition=Q(target_idea__isnull=False, target_comment__isnull=True)
                | Q(target_idea__isnull=True, target_comment__isnull=False),
                name="moderationaction_one_target",
            ),
            models.CheckConstraint(
                condition=~Q(action="HIDE")
                | Q(justification__isnull=False, justification__regex=r"\S"),
                name="moderationaction_hide_justified",
            ),
        ]

    def __str__(self):
        return f"ModerationAction {self.pk}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            stored = type(self).objects.filter(pk=self.pk).values().get()
            changed = {name for name, value in stored.items() if getattr(self, name) != value}
            if changed - {"justification"}:
                raise ValueError(
                    "ModerationAction is permanent; only the justification can be edited"
                )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("ModerationAction is permanent")
