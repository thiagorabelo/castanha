import re
from uuid import UUID

from django.http import Http404, HttpResponse, StreamingHttpResponse
from django.utils.http import content_disposition_header
from ninja import File, Router, Status
from ninja.files import UploadedFile

from apps.attachments import services, storage
from apps.attachments.models import Attachment
from apps.attachments.schemas import AttachmentCreatedOut, AttachmentDeletedOut, visible_name
from apps.ideas.policies import can_view_idea
from apps.ideas.services import get_visible_idea

router = Router()
RANGE = re.compile(r"bytes=(\d*)-(\d*)", re.ASCII)


@router.post("/ideas/{uuid:idea_id}/attachments", response={201: AttachmentCreatedOut})
def add_attachment(request, idea_id: UUID, file: File[UploadedFile]):
    idea = get_visible_idea(request.user, idea_id)
    attachment, attachment.warnings, attachment.evaluation_cancelled = services.add_attachment(
        request.user, idea, file
    )
    return Status(201, attachment)


@router.delete(
    "/ideas/{uuid:idea_id}/attachments/{uuid:attachment_id}", response=AttachmentDeletedOut
)
def delete_attachment(request, idea_id: UUID, attachment_id: UUID):
    idea = get_visible_idea(request.user, idea_id)
    return {"evaluation_cancelled": services.delete_attachment(request.user, idea, attachment_id)}


def _requested_range(header, size):
    """(start, end) of a single range, None to send everything, or ValueError if outside."""
    match = RANGE.fullmatch(header or "")
    if match is None or match.groups() == ("", ""):
        return None
    first, last = match.groups()
    if first == "":
        start, end = max(size - int(last), 0), size - 1
    else:
        start, end = int(first), min(int(last or size), size - 1)
        if last and int(last) < start:
            return None
    if start >= size:
        raise ValueError
    return start, end


@router.get("/attachments/{uuid:attachment_id}/download", url_name="download_attachment")
def download_attachment(request, attachment_id: UUID):
    """The only way out of the storage: permission, name and headers are decided here (FR-014)."""
    attachment = Attachment.objects.select_related("idea").filter(pk=attachment_id).first()
    if attachment is None or not can_view_idea(request.user, attachment.idea):
        raise Http404
    size = attachment.size_bytes
    try:
        requested = _requested_range(request.headers.get("Range"), size)
    except ValueError:
        return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})
    start, end = requested or (0, size - 1)
    chunks = storage.stream(attachment.storage_key, start, end)
    if chunks is None:
        raise Http404
    headers = {
        "Content-Type": attachment.mime_type,
        "Content-Length": str(end - start + 1),
        "Content-Disposition": content_disposition_header(
            True, visible_name(attachment, request.user)
        ),
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "Cache-Control": "private, no-store",
        "Accept-Ranges": "bytes",
    }
    if requested:
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    return StreamingHttpResponse(chunks, status=206 if requested else 200, headers=headers)
