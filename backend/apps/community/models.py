import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Length
from django.db.models.lookups import LessThanOrEqual

COMMENT_MAX_LENGTH = 5000


class Vote(models.Model):
    """One person's stars on one idea. Never serialize `stars` to anyone else (FR-035)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idea = models.ForeignKey("ideas.Idea", models.CASCADE, related_name="votes")
    voter = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="votes")
    stars = models.SmallIntegerField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["idea", "voter"], name="vote_one_per_voter"),
            models.CheckConstraint(condition=Q(stars__gte=1, stars__lte=5), name="vote_stars_1_5"),
        ]
        indexes = [models.Index(fields=["updated_at"], name="vote_updated")]

    def __str__(self):
        return f"Vote {self.pk}"


class Comment(models.Model):
    """A comment or a reply. The name is always shown, with no mark of authorship (FR-042)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idea = models.ForeignKey("ideas.Idea", models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="comments")
    # A reply must be to a comment of the same idea; the service checks it.
    parent = models.ForeignKey(
        "self", models.CASCADE, null=True, blank=True, related_name="replies"
    )
    text = models.TextField()
    is_hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        indexes = [models.Index(fields=["idea", "created_at"], name="comment_idea_created")]
        constraints = [
            models.CheckConstraint(condition=Q(text__regex=r"\S"), name="comment_text_not_blank"),
            models.CheckConstraint(
                condition=LessThanOrEqual(Length("text"), COMMENT_MAX_LENGTH),
                name="comment_text_length",
            ),
        ]

    def __str__(self):
        return f"Comment {self.pk}"
