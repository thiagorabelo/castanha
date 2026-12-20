"""The only place that decides what leaves the system (FR-017, contracts/ai-evaluation.md).

It reads the title, the description and the attachments, under their generated names, and nothing
else: no person, original file name, vote, comment, status or date.
"""

import io
import logging
from dataclasses import dataclass, field

from django.conf import settings
from pypdf import PdfReader

from apps.attachments import storage
from apps.attachments.models import Attachment

logger = logging.getLogger(__name__)


@dataclass
class ImageInput:
    content: bytes
    mime_type: str


@dataclass
class AIPayload:
    text: str
    images: list[ImageInput] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)  # generated names


def _pdf_text(attachment):
    """Empty when there is nothing readable, as in a scanned document."""
    content = storage.read(attachment.storage_key)
    limit = settings.AI_PDF_MAX_CHARS
    text = ""
    try:
        for page in PdfReader(io.BytesIO(content)).pages:
            text += page.extract_text() + "\n"
            if len(text) >= limit:
                break
    except Exception as exc:  # the parser raises many types; evaluate with what was read
        logger.warning("text of attachment %s not extracted: %s", attachment.pk, exc)
    return text[:limit].strip()


def build_ai_payload(idea):
    parts = [f"Título: {idea.title}", f"Descrição:\n{idea.description}"]
    payload = AIPayload(text="")
    for attachment in idea.attachments.all():
        if attachment.kind == Attachment.Kind.PDF and (text := _pdf_text(attachment)):
            parts.append(f"Anexo {attachment.display_name}:\n{text}")
        elif attachment.kind == Attachment.Kind.IMAGE and settings.AI_SUPPORTS_VISION:
            payload.images.append(
                ImageInput(storage.read(attachment.storage_key), attachment.mime_type)
            )
        else:
            payload.skipped.append(attachment.display_name)
    payload.text = "\n\n".join(parts)
    return payload
