"""Sending and deleting attachments (T042; FR-012, FR-013, FR-028, contracts/api.md)."""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.ai_evaluation.models import AIEvaluation
from apps.attachments.models import Attachment
from apps.ideas.models import IdeaStatus
from tests.conftest import stored_keys
from tests.factories import AIEvaluationFactory, AttachmentFactory, IdeaFactory
from tests.fixtures import files

pytestmark = pytest.mark.django_db


@pytest.fixture
def draft(user_client):
    return IdeaFactory(author=user_client.user)


def send(client, idea, content, name="joao_silva.pdf", content_type="application/pdf"):
    return client.post(
        f"/api/v1/ideas/{idea.pk}/attachments",
        {"file": SimpleUploadedFile(name, content, content_type)},
    )


def assert_refused(response, status, code, idea, storage):
    assert (response.status_code, response.json()["code"]) == (status, code)
    assert not Attachment.objects.filter(idea=idea, display_name__startswith="anexo-x").exists()
    assert stored_keys(storage) == set()
    idea.refresh_from_db()
    assert idea.content_version == 1


def test_pdf(user_client, draft, storage):
    response = send(user_client, draft, files.pdf_with_everything())
    assert response.status_code == 201
    attachment = Attachment.objects.get()
    assert response.json() == {
        "id": str(attachment.pk),
        "name": "joao_silva.pdf",
        "kind": "PDF",
        "mime_type": "application/pdf",
        "size_bytes": attachment.size_bytes,
        "metadata_stripped": True,
        "download_url": f"/api/v1/attachments/{attachment.pk}/download",
        "warnings": ["SIGNATURE_REMOVED"],
        "evaluation_cancelled": False,
    }
    assert stored_keys(storage) == {attachment.storage_key}
    stored = storage.Object(attachment.storage_key).get()["Body"].read()
    assert len(stored) == attachment.size_bytes
    assert not files.mentions(files.bytes_of_pdf(stored), files.SECRET)
    assert "joao" not in attachment.storage_key + attachment.display_name
    draft.refresh_from_db()
    assert draft.content_version == 2


@pytest.mark.parametrize(
    ("content", "name", "mime_type", "extension", "warnings"),
    [
        (files.pdf(), "a.pdf", "application/pdf", "pdf", []),
        (files.image("JPEG"), "a.png", "image/jpeg", "jpg", []),
        (files.image("PNG"), "a.png", "image/png", "png", []),
        (files.image("WEBP"), "a.webp", "image/webp", "webp", []),
        (files.MP4, "a.mp4", "video/mp4", "mp4", ["VIDEO_METADATA_KEPT"]),
        (files.WEBM, "a.webm", "video/webm", "webm", ["VIDEO_METADATA_KEPT"]),
        (files.MOV, "a.mov", "video/quicktime", "mov", ["VIDEO_METADATA_KEPT"]),
    ],
)
def test_accepted_formats(
    user_client, draft, storage, content, name, mime_type, extension, warnings
):
    body = send(user_client, draft, content, name, "text/html").json()
    assert (body["mime_type"], body["warnings"]) == (mime_type, warnings)
    assert body["metadata_stripped"] is (not warnings)
    assert Attachment.objects.get().display_name.endswith(f".{extension}")


@pytest.mark.parametrize(
    ("content", "status", "code"),
    [
        (b"<html><script>alert(1)</script></html>", 415, "unsupported_type"),
        (b"MZ" + b"\x00" * 100, 415, "unsupported_type"),
        (files.password_pdf(), 422, "metadata_not_removable"),
        (files.image("JPEG")[:400], 422, "metadata_not_removable"),
    ],
)
def test_refused_files_leave_nothing_behind(user_client, draft, storage, content, status, code):
    assert_refused(send(user_client, draft, content, "a.png"), status, code, draft, storage)
    assert not Attachment.objects.exists()


def test_size_limits(user_client, draft, storage, settings):
    settings.ATTACHMENT_MAX_MB = 0
    settings.ATTACHMENT_MAX_VIDEO_MB = 1
    response = send(user_client, draft, files.pdf())
    assert_refused(response, 413, "file_too_large", draft, storage)
    assert "0 MB" in response.json()["message"]
    assert send(user_client, draft, files.MP4).status_code == 201
    big = files.MP4 + b"\x00" * 1024 * 1024
    response = send(user_client, draft, big)
    assert response.status_code == 413 and "1 MB" in response.json()["message"]
    assert Attachment.objects.count() == 1


def test_count_limit(user_client, draft, storage, settings):
    settings.ATTACHMENT_MAX_COUNT = 2
    AttachmentFactory.create_batch(2, idea=draft)
    response = send(user_client, draft, files.pdf())
    assert_refused(response, 409, "too_many_attachments", draft, storage)
    assert "2" in response.json()["message"]


def test_only_the_author_of_a_draft(user_client, lab_client, draft, storage):
    attachment = AttachmentFactory(idea=draft)
    url = f"/api/v1/ideas/{draft.pk}/attachments/{attachment.pk}"
    assert send(lab_client, draft, files.pdf()).status_code == 404
    assert lab_client.delete(url).status_code == 404
    draft.status, draft.published_at = IdeaStatus.IN_REVIEW, draft.created_at
    draft.save()
    assert send(lab_client, draft, files.pdf()).status_code == 403
    assert lab_client.delete(url).status_code == 403
    for response in (send(user_client, draft, files.pdf()), user_client.delete(url)):
        assert (response.status_code, response.json()["code"]) == (409, "not_editable")
    assert Attachment.objects.count() == 1 and stored_keys(storage) == set()


def test_delete(user_client, draft, storage):
    attachment = AttachmentFactory(idea=draft)
    other = AttachmentFactory(idea=IdeaFactory(author=user_client.user))
    base = f"/api/v1/ideas/{draft.pk}/attachments"
    assert user_client.delete(f"{base}/{other.pk}").status_code == 404
    response = user_client.delete(f"{base}/{attachment.pk}")
    assert (response.status_code, response.json()) == (200, {"evaluation_cancelled": False})
    draft.refresh_from_db()
    assert draft.content_version == 2
    assert Attachment.objects.get() == other


def test_both_changes_cancel_a_waiting_evaluation(user_client, draft, storage):
    AIEvaluationFactory(idea=draft)
    sent = send(user_client, draft, files.pdf()).json()
    assert sent["evaluation_cancelled"] is True
    AIEvaluationFactory(idea=draft)
    response = user_client.delete(f"/api/v1/ideas/{draft.pk}/attachments/{sent['id']}")
    assert response.json() == {"evaluation_cancelled": True}
    assert not AIEvaluation.objects.exists()


def test_original_name_is_only_a_name(user_client, draft, storage):
    response = send(user_client, draft, files.pdf(), "x" * 300 + ".pdf")
    assert response.status_code == 201
    name = response.json()["name"]
    assert len(name) == 255 and name.endswith(".pdf")


def test_missing_file(user_client, draft):
    response = user_client.post(f"/api/v1/ideas/{draft.pk}/attachments", {"file": ""})
    assert response.status_code == 422


def test_nothing_stays_in_the_storage_when_the_record_fails(draft, storage, monkeypatch):
    from apps.attachments import services

    def fail(*args, **kwargs):
        raise RuntimeError

    monkeypatch.setattr(Attachment.objects, "create", fail)
    upload = SimpleUploadedFile("a.pdf", files.pdf())
    with pytest.raises(RuntimeError):
        services.add_attachment(draft.author, draft, upload)
    assert stored_keys(storage) == set()
    assert isinstance(upload.file, io.BytesIO)
