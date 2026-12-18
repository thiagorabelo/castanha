"""Download through the backend (T043; FR-014, FR-029, SC-014)."""

import pytest

from apps.ideas.models import IdeaStatus
from tests.conftest import logged_in
from tests.factories import IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db
CONTENT = b"0123456789"
TYPES = {
    "application/pdf": ("PDF", "pdf"),
    "image/jpeg": ("IMAGE", "jpg"),
    "image/png": ("IMAGE", "png"),
    "image/webp": ("IMAGE", "webp"),
    "video/mp4": ("VIDEO", "mp4"),
    "video/webm": ("VIDEO", "webm"),
    "video/quicktime": ("VIDEO", "mov"),
}


def attachment_of(attach, idea, mime_type="application/pdf"):
    kind, extension = TYPES[mime_type]
    return attach(
        idea,
        mime_type=mime_type,
        kind=kind,
        original_name=f"João Silva.{extension}",
        display_name=f"anexo-0a1b2c3d.{extension}",
    )


def get(client, attachment, **headers):
    return client.get(f"/api/v1/attachments/{attachment.pk}/download", headers=headers)


def body(response):
    return b"".join(response.streaming_content)


@pytest.mark.parametrize("mime_type", TYPES)
def test_headers_and_names(attach, user_client, lab_client, management_client, mime_type):
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW)
    attachment = attachment_of(attach, idea, mime_type)
    extension = TYPES[mime_type][1]
    generated = f'attachment; filename="anexo-0a1b2c3d.{extension}"'
    original = f"attachment; filename*=utf-8''Jo%C3%A3o%20Silva.{extension}"
    for client, disposition in (
        (user_client, generated),
        (management_client, generated),
        (lab_client, original),
        (logged_in(idea.author), original),
    ):
        response = get(client, attachment)
        assert response.status_code == 200
        assert body(response) == CONTENT
        headers = {
            "Content-Disposition": disposition,
            "Content-Type": mime_type,
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "Cache-Control": "private, no-store",
            "Content-Length": "10",
            "Accept-Ranges": "bytes",
        }
        assert {name: response[name] for name in headers} == headers


def test_revealing_the_author_does_not_reveal_the_original_name(attach, user_client):
    attachment = attachment_of(attach, IdeaFactory(status=IdeaStatus.PRIORITIZED))
    assert "anexo-" in get(user_client, attachment)["Content-Disposition"]


@pytest.mark.parametrize(
    ("requested", "expected", "content_range"),
    [
        ("bytes=0-3", b"0123", "bytes 0-3/10"),
        ("bytes=4-", b"456789", "bytes 4-9/10"),
        ("bytes=-2", b"89", "bytes 8-9/10"),
        ("bytes=8-99", b"89", "bytes 8-9/10"),
        ("bytes=-99", CONTENT, "bytes 0-9/10"),
    ],
)
def test_range(attach, user_client, requested, expected, content_range):
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW)
    response = get(user_client, attachment_of(attach, idea, "video/mp4"), Range=requested)
    assert response.status_code == 206
    assert body(response) == expected
    assert response["Content-Range"] == content_range
    assert response["Content-Length"] == str(len(expected))
    assert response["X-Content-Type-Options"] == "nosniff"


def test_unusable_ranges(attach, user_client):
    attachment = attachment_of(attach, IdeaFactory(status=IdeaStatus.IN_REVIEW))
    for ignored in ("bytes=0-1,3-4", "bytes=5-2", "items=0-1", "bytes=-", "bytes=a-b"):
        assert get(user_client, attachment, Range=ignored).status_code == 200
    for outside in ("bytes=10-", "bytes=-0"):
        response = get(user_client, attachment, Range=outside)
        assert (response.status_code, response["Content-Range"]) == (416, "bytes */10")


@pytest.mark.parametrize("mime_type", TYPES)
def test_follows_the_current_visibility_of_the_idea(attach, user_client, lab_client, mime_type):
    idea = IdeaFactory()
    author = logged_in(idea.author)
    attachment = attachment_of(attach, idea, mime_type)

    def statuses():
        return [get(client, attachment).status_code for client in (author, lab_client, user_client)]

    assert statuses() == [200, 404, 404]
    idea.status, idea.published_at = IdeaStatus.IN_REVIEW, idea.created_at
    idea.save()
    assert statuses() == [200, 200, 200]
    idea.is_hidden = True
    idea.save()
    assert statuses() == [200, 200, 404]


def test_without_session_or_file(client, attach, storage):
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW)
    attachment = attachment_of(attach, idea)
    assert get(client, attachment).status_code == 401
    storage.Object(attachment.storage_key).delete()
    assert get(logged_in(UserFactory()), attachment).status_code == 404
