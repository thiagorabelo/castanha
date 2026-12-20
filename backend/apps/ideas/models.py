import uuid

from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector, SearchVectorField
from django.core.validators import MaxLengthValidator
from django.db import models
from django.db.models import F, Q, Value
from django.db.models.functions import Cast, Length, NullIf
from django.db.models.lookups import LessThanOrEqual

from apps.ideas.search import fold_plural

DESCRIPTION_MAX_LENGTH = 10_000


class IdeaStatus(models.TextChoices):
    DRAFT = "DRAFT", "Rascunho"
    IN_REVIEW = "IN_REVIEW", "Em avaliação"
    REVIEW_CLOSED = "REVIEW_CLOSED", "Avaliação encerrada"
    SENT_TO_MANAGEMENT = "SENT_TO_MANAGEMENT", "Levada à gestão"
    PRIORITIZED = "PRIORITIZED", "Priorizada"
    IN_EXECUTION = "IN_EXECUTION", "Em execução"
    IMPLEMENTED = "IMPLEMENTED", "Implantada"
    ARCHIVED = "ARCHIVED", "Arquivada"


OPEN_DISCUSSION = {
    IdeaStatus.IN_REVIEW,
    IdeaStatus.REVIEW_CLOSED,
    IdeaStatus.SENT_TO_MANAGEMENT,
    IdeaStatus.PRIORITIZED,
}


class ActorRole(models.TextChoices):
    AUTHOR = "AUTHOR", "Autor"
    LAB = "LAB", "Laboratório de Inovação"
    MANAGEMENT = "MANAGEMENT", "Gestão"


class Idea(models.Model):
    """Never serialize `author` directly: see apps/ideas/policies.py."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, related_name="ideas", verbose_name="autor"
    )
    title = models.CharField(verbose_name="título", max_length=150)
    description = models.TextField(
        verbose_name="descrição", validators=[MaxLengthValidator(DESCRIPTION_MAX_LENGTH)]
    )
    status = models.CharField(
        verbose_name="status", max_length=20, choices=IdeaStatus, default=IdeaStatus.DRAFT
    )
    content_version = models.PositiveIntegerField(verbose_name="versão do conteúdo", default=1)
    published_at = models.DateTimeField(verbose_name="publicada em", null=True, blank=True)
    author_revealed = models.BooleanField(verbose_name="autor revelado", default=False)
    revealed_at = models.DateTimeField(verbose_name="revelado em", null=True, blank=True)
    is_hidden = models.BooleanField(verbose_name="oculta", default=False)
    vote_count = models.IntegerField(verbose_name="quantidade de votos", default=0)
    vote_sum = models.IntegerField(verbose_name="soma das notas", default=0)
    # Title and description only: the author must never be findable (research R1).
    search_vector = models.GeneratedField(
        expression=(
            SearchVector(fold_plural(F("title")), weight="A", config="pt_unaccent")
            + SearchVector(fold_plural(F("description")), weight="B", config="pt_unaccent")
        ),
        output_field=SearchVectorField(),
        db_persist=True,
        verbose_name="vetor de busca",
    )
    created_at = models.DateTimeField(verbose_name="criada em", auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name="atualizada em", auto_now=True)

    class Meta:
        verbose_name = "ideia"
        verbose_name_plural = "ideias"
        indexes = [
            GinIndex("search_vector", name="idea_search"),
            models.Index(fields=["status", "is_hidden", "-published_at"], name="idea_catalog"),
            models.Index(
                (Cast("vote_sum", models.DecimalField()) / NullIf(F("vote_count"), Value(0))).desc(
                    nulls_last=True
                ),
                F("vote_count").desc(),
                name="idea_rating",
            ),
            models.Index(fields=["author", "-created_at"], name="idea_mine"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(status=IdeaStatus.DRAFT, published_at__isnull=True)
                | (~Q(status=IdeaStatus.DRAFT) & Q(published_at__isnull=False)),
                name="idea_published_at_unless_draft",
            ),
            models.CheckConstraint(
                condition=Q(author_revealed=False) | ~Q(status=IdeaStatus.DRAFT),
                name="idea_draft_not_revealed",
            ),
            models.CheckConstraint(
                condition=Q(
                    vote_count__gte=0,
                    vote_sum__gte=F("vote_count"),
                    vote_sum__lte=F("vote_count") * 5,
                ),
                name="idea_votes_consistent",
            ),
            models.CheckConstraint(
                condition=LessThanOrEqual(Length("description"), DESCRIPTION_MAX_LENGTH),
                name="idea_description_length",
            ),
            models.CheckConstraint(
                condition=Q(title__regex=r"\S", description__regex=r"\S"),
                name="idea_text_not_blank",
            ),
        ]

    def __str__(self):
        return f"Idea {self.pk}"

    @property
    def average(self):
        """One decimal place, or None without votes."""
        return round(self.vote_sum / self.vote_count, 1) if self.vote_count else None

    @property
    def voting_open(self):
        return self.status == IdeaStatus.IN_REVIEW

    @property
    def discussion_open(self):
        return self.status in OPEN_DISCUSSION

    @property
    def editable(self):
        return self.status == IdeaStatus.DRAFT

    @property
    def in_catalog(self):
        return self.status != IdeaStatus.DRAFT and not self.is_hidden


class StatusChangeQuerySet(models.QuerySet):
    def update(self, **kwargs):
        if kwargs.keys() - {"justification"}:
            raise ValueError("StatusChange is permanent; only the justification can be edited")
        return super().update(**kwargs)

    def delete(self):
        raise ValueError("StatusChange is permanent")


class StatusChange(models.Model):
    """Permanent record of a transition. Only `justification` can be corrected (FR-102)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idea = models.ForeignKey(
        Idea, models.CASCADE, related_name="status_changes", verbose_name="ideia"
    )
    from_status = models.CharField(verbose_name="de", max_length=20, choices=IdeaStatus)
    to_status = models.CharField(verbose_name="para", max_length=20, choices=IdeaStatus)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, related_name="+", verbose_name="feito por"
    )
    actor_role = models.CharField(verbose_name="papel", max_length=10, choices=ActorRole)
    actor_is_author = models.BooleanField(verbose_name="feito pelo autor")
    is_revert = models.BooleanField(verbose_name="reversão", default=False)
    reverts = models.OneToOneField(
        "self",
        models.PROTECT,
        null=True,
        blank=True,
        related_name="reverted_by",
        verbose_name="reverte",
    )
    justification = models.TextField(  # noqa: DJ001 - null = not asked
        verbose_name="justificativa", null=True, blank=True
    )
    created_at = models.DateTimeField(verbose_name="data", auto_now_add=True)

    objects = StatusChangeQuerySet.as_manager()

    class Meta:
        verbose_name = "mudança de status"
        verbose_name_plural = "mudanças de status"
        constraints = [
            models.CheckConstraint(
                condition=Q(is_revert=False)
                | Q(justification__isnull=False, justification__regex=r"\S"),
                name="statuschange_revert_justified",
            ),
        ]

    def __str__(self):
        return f"StatusChange {self.pk}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            stored = type(self).objects.filter(pk=self.pk).values().get()
            changed = {name for name, value in stored.items() if getattr(self, name) != value}
            if changed - {"justification"}:
                raise ValueError("StatusChange is permanent; only the justification can be edited")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("StatusChange is permanent")
