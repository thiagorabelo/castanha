from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.attachments import storage
from apps.attachments.models import Attachment

# An upload writes the file just before its record.
MINIMUM_AGE = timedelta(hours=1)


@shared_task
def delete_orphan_files():
    """Daily: files without a record, left by a removal or an upload that failed (FR-021)."""
    candidates = list(storage.keys_older_than(timezone.now() - MINIMUM_AGE))
    known = set(Attachment.objects.values_list("storage_key", flat=True))
    for key in candidates:
        if key not in known:
            storage.delete(key)
