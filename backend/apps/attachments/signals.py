import logging

from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.attachments import storage
from apps.attachments.models import Attachment

logger = logging.getLogger(__name__)


@receiver(post_delete, sender=Attachment)
def delete_file_after_commit(sender, instance, **kwargs):
    """Also covers cascades and the emergency panel (FR-021)."""
    transaction.on_commit(lambda: _delete(instance.pk, instance.storage_key))


def _delete(attachment_id, key):
    try:
        storage.delete(key)
    except Exception as exc:  # the daily job tries again
        logger.warning("file of attachment %s not deleted: %s", attachment_id, exc)
