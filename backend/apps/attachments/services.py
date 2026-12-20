"""Sending and deleting attachments of a draft (FR-012, FR-013, FR-021, FR-028)."""

import os
import secrets
import uuid

from django.conf import settings
from django.core.files import File
from django.http import Http404

from apps.attachments import storage
from apps.attachments.detection import HEAD_BYTES, detect
from apps.attachments.models import Attachment
from apps.attachments.stripping import strip
from apps.ideas.services import edit_draft
from config.errors import DomainError

SIGNATURE_REMOVED = "SIGNATURE_REMOVED"
VIDEO_METADATA_KEPT = "VIDEO_METADATA_KEPT"


def _check_count(idea):
    limit = settings.ATTACHMENT_MAX_COUNT
    if idea.attachments.count() >= limit:
        raise DomainError(
            409,
            "too_many_attachments",
            f"Cada ideia pode ter até {limit} anexos. Exclua um deles antes de enviar outro.",
        )


def _check_size(size, kind):
    is_video = kind == Attachment.Kind.VIDEO
    limit = settings.ATTACHMENT_MAX_VIDEO_MB if is_video else settings.ATTACHMENT_MAX_MB
    if size > limit * 1024 * 1024:
        what = "Vídeos" if is_video else "PDFs e imagens"
        raise DomainError(
            413, "file_too_large", f"O arquivo é grande demais. {what} podem ter até {limit} MB."
        )


def _original_name(name):
    """The end of a long name is kept, because of the extension."""
    stem, extension = os.path.splitext("".join(c for c in name if c.isprintable()))
    extension = extension[:20]
    return stem[: 255 - len(extension)] + extension or "arquivo"


def add_attachment(user, idea, upload):
    """Checks, cleans and stores one file. Returns (attachment, warnings, evaluation_cancelled).

    The file is cleaned and written before the idea is locked, because both may take long.
    """
    with edit_draft(user, idea) as edit:  # cheap refusals first; nothing changes here
        _check_count(edit.idea)

    found = detect(upload.read(HEAD_BYTES))
    _check_size(upload.size, found.kind)
    upload.seek(0)

    warnings = []
    if found.kind == Attachment.Kind.VIDEO:
        file, size = upload, upload.size
        warnings.append(VIDEO_METADATA_KEPT)
    else:
        clean, signature_removed = strip(upload, found.mime_type)
        file, size = File(clean), clean.getbuffer().nbytes
        if signature_removed:
            warnings.append(SIGNATURE_REMOVED)

    key = f"{storage.PREFIX}{uuid.uuid4()}"
    storage.save(key, file)
    try:
        with edit_draft(user, idea) as edit:
            _check_count(edit.idea)
            attachment = Attachment.objects.create(
                idea=edit.idea,
                storage_key=key,
                original_name=_original_name(upload.name),
                display_name=f"anexo-{secrets.token_hex(4)}.{found.extension}",
                mime_type=found.mime_type,
                kind=found.kind,
                size_bytes=size,
                metadata_stripped=found.kind != Attachment.Kind.VIDEO,
            )
            edit.content_changed()
    except BaseException:
        storage.delete(key)
        raise
    return attachment, warnings, edit.evaluation_cancelled


def delete_attachment(user, idea, attachment_id):
    """Returns whether a waiting evaluation was cancelled. See signals.py for the file itself."""
    with edit_draft(user, idea) as edit:
        attachment = edit.idea.attachments.filter(pk=attachment_id).first()
        if attachment is None:
            raise Http404
        attachment.delete()
        edit.content_changed()
    return edit.evaluation_cancelled
