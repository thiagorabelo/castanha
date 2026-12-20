"""Automatic deletion of access refusals (FR-107, research R14)."""

from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.accounts.models import AccessRefusal


def delete_expired_access_refusals():
    """Deletes the refusals older than ACCESS_REFUSAL_RETENTION_DAYS; returns how many."""
    limit = timezone.now() - timedelta(days=settings.ACCESS_REFUSAL_RETENTION_DAYS)
    deleted, _ = AccessRefusal.objects.filter(created_at__lt=limit).delete()
    return deleted
