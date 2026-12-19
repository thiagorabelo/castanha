import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q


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
