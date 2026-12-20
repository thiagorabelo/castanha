"""File type by content only; the name and the declared type are ignored (FR-012, research R5)."""

from typing import NamedTuple

import magic

from apps.attachments.models import Attachment
from config.errors import DomainError

HEAD_BYTES = 8192


class FileType(NamedTuple):
    mime_type: str
    kind: str
    extension: str


ACCEPTED = {
    found.mime_type: found
    for found in (
        FileType("application/pdf", Attachment.Kind.PDF, "pdf"),
        FileType("image/jpeg", Attachment.Kind.IMAGE, "jpg"),
        FileType("image/png", Attachment.Kind.IMAGE, "png"),
        FileType("image/webp", Attachment.Kind.IMAGE, "webp"),
        FileType("video/mp4", Attachment.Kind.VIDEO, "mp4"),
        FileType("video/webm", Attachment.Kind.VIDEO, "webm"),
        FileType("video/quicktime", Attachment.Kind.VIDEO, "mov"),
    )
}


class UnsupportedType(DomainError):
    def __init__(self):
        super().__init__(
            415,
            "unsupported_type",
            "Formato não aceito. Envie PDF, imagem (JPEG, PNG ou WebP) ou vídeo (MP4, WebM ou "
            "MOV). O formato é conferido pelo conteúdo do arquivo, não pelo nome.",
        )


def detect(head):
    """Type of the file that starts with these bytes; refuses anything not on the list."""
    found = ACCEPTED.get(magic.from_buffer(head[:HEAD_BYTES], mime=True))
    # libmagic also finds the PDF mark after other content, such as an HTML page.
    misplaced = found and found.extension == "pdf" and not head.lstrip().startswith(b"%PDF-")
    if found is None or misplaced:
        raise UnsupportedType
    return found
