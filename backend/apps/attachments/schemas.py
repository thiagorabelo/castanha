from typing import Literal
from uuid import UUID

from django.urls import reverse
from ninja import Schema

from apps.ideas.policies import can_see_original_filename


class AttachmentOut(Schema):
    id: UUID
    name: str
    kind: Literal["PDF", "IMAGE", "VIDEO"]
    mime_type: str
    size_bytes: int
    metadata_stripped: bool
    download_url: str

    @staticmethod
    def resolve_name(obj, context):
        return visible_name(obj, context["request"].user)

    @staticmethod
    def resolve_download_url(obj):
        return reverse("api-1:download_attachment", args=[obj.pk])


class AttachmentCreatedOut(AttachmentOut):
    warnings: list[Literal["SIGNATURE_REMOVED", "VIDEO_METADATA_KEPT"]]
    evaluation_cancelled: bool


class AttachmentDeletedOut(Schema):
    evaluation_cancelled: bool


def visible_name(attachment, user):
    """The original name may identify the author (FR-029)."""
    if can_see_original_filename(user, attachment.idea):
        return attachment.original_name
    return attachment.display_name
