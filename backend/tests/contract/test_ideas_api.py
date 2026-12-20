"""Ideas: create, list, read, edit, delete and publish (T038; contracts/api.md)."""

import uuid

import pytest
from django.utils import timezone

from apps.ai_evaluation.models import AIEvaluation
from apps.ideas.models import Idea, IdeaStatus
from tests.factories import AIEvaluationFactory, AttachmentFactory, IdeaFactory

pytestmark = pytest.mark.django_db
JSON = "application/json"
TEXT = {"title": "Painel de filas", "description": "Mostra as filas do atendimento."}


def code(response):
    return response.status_code, response.json()["code"]


def published(**fields):
    return IdeaFactory(status=IdeaStatus.IN_REVIEW, **fields)


def test_create_a_draft(user_client):
    response = user_client.post("/api/v1/ideas", TEXT, JSON)
    assert response.status_code == 201
    idea = Idea.objects.get()
    assert response.json() == {
        "id": str(idea.pk),
        **TEXT,
        "status": "DRAFT",
        "published_at": None,
        "average": None,
        "vote_count": 0,
        "author": {"id": str(user_client.user.pk), "name": user_client.user.full_name},
        "is_hidden": False,
        "attachments": [],
        "voting_open": False,
        "discussion_open": False,
        "editable": True,
        "content_version": 1,
        "my_vote": None,
        "can_vote": False,
        "vote_block_reason": "VOTING_CLOSED",
        "allowed_transitions": [],
        "can_revert": False,
        "can_prioritize": False,
    }


@pytest.mark.parametrize(
    "fields",
    [
        {"title": ""},
        {"title": "   "},
        {"title": "x" * 151},
        {"title": "a\x00b"},
        {"description": " \n "},
        {"description": "x" * 10_001},
        {"description": "a\x00b"},
    ],
)
def test_invalid_text(user_client, fields):
    draft = IdeaFactory(author=user_client.user)
    for response in (
        user_client.post("/api/v1/ideas", TEXT | fields, JSON),
        user_client.patch(f"/api/v1/ideas/{draft.pk}", fields, JSON),
    ):
        assert code(response) == (422, "validation_error")
    assert Idea.objects.count() == 1


def test_text_limits(user_client):
    data = {"title": "x" * 150, "description": "ã" * 10_000}
    assert user_client.post("/api/v1/ideas", data, JSON).status_code == 201
    assert user_client.post("/api/v1/ideas", {"title": "x"}, JSON).status_code == 422


def test_list_has_published_ideas_only_newest_first(user_client):
    old = published(published_at=timezone.now() - timezone.timedelta(days=2))
    new = published(vote_count=3, vote_sum=13)
    IdeaFactory(author=user_client.user)
    published(is_hidden=True)
    body = user_client.get("/api/v1/ideas").json()
    assert body["count"] == 2
    assert [item["id"] for item in body["items"]] == [str(new.pk), str(old.pk)]
    assert body["items"][0] == {
        "id": str(new.pk),
        "title": new.title,
        "status": "IN_REVIEW",
        "published_at": body["items"][0]["published_at"],
        "average": 4.3,
        "vote_count": 3,
        "author": None,
        "is_hidden": False,
    }


def test_list_is_paginated(user_client):
    for _ in range(3):
        published()
    body = user_client.get("/api/v1/ideas?limit=2&offset=2").json()
    assert (len(body["items"]), body["count"]) == (1, 3)


def test_mine_has_every_status(user_client):
    mine = [
        IdeaFactory(author=user_client.user),
        published(author=user_client.user, is_hidden=True),
        IdeaFactory(author=user_client.user, status=IdeaStatus.ARCHIVED),
    ]
    published()
    body = user_client.get("/api/v1/ideas/mine").json()
    assert [item["id"] for item in body["items"]] == [str(idea.pk) for idea in reversed(mine)]
    assert [item["is_hidden"] for item in body["items"]] == [False, True, False]


def test_someone_elses_draft_does_not_exist(user_client, lab_client, management_client):
    draft = IdeaFactory()
    missing = uuid.uuid4()
    for client in (user_client, lab_client, management_client):
        answers = []
        for idea_id in (draft.pk, missing):
            url = f"/api/v1/ideas/{idea_id}"
            answers.append(
                [
                    (response.status_code, response.json())
                    for response in (
                        client.get(url),
                        client.patch(url, {"title": "x"}, JSON),
                        client.delete(url),
                        client.post(f"{url}/publish"),
                    )
                ]
            )
        assert answers[0] == answers[1]
        assert {status for status, _ in answers[0]} == {404}
    assert Idea.objects.filter(pk=draft.pk, status="DRAFT").exists()


def test_hidden_idea(user_client, lab_client):
    mine = published(author=user_client.user, is_hidden=True)
    other = published(is_hidden=True)
    assert user_client.get(f"/api/v1/ideas/{mine.pk}").json()["is_hidden"] is True
    assert user_client.get(f"/api/v1/ideas/{other.pk}").status_code == 404
    assert lab_client.get(f"/api/v1/ideas/{other.pk}").json()["is_hidden"] is True


def test_detail_for_other_people_has_no_trace_of_the_author(user_client):
    idea = published()
    attachment = AttachmentFactory(idea=idea, original_name="joao_silva.pdf")
    body = user_client.get(f"/api/v1/ideas/{idea.pk}").json()
    assert (body["author"], body["editable"], body["content_version"]) == (None, False, None)
    assert body["attachments"] == [
        {
            "id": str(attachment.pk),
            "name": attachment.display_name,
            "kind": "PDF",
            "mime_type": "application/pdf",
            "size_bytes": 10,
            "metadata_stripped": True,
            "download_url": f"/api/v1/attachments/{attachment.pk}/download",
        }
    ]


def test_author_and_lab_see_the_original_file_name(lab_client, user_client):
    idea = published(author=user_client.user)
    AttachmentFactory(idea=idea, original_name="joao_silva.pdf")
    for client in (lab_client, user_client):
        body = client.get(f"/api/v1/ideas/{idea.pk}").json()
        assert body["attachments"][0]["name"] == "joao_silva.pdf"
        assert body["author"]["id"] == str(user_client.user.pk)


def test_edit(user_client):
    draft = IdeaFactory(author=user_client.user)
    response = user_client.patch(f"/api/v1/ideas/{draft.pk}", {"title": " Novo "}, JSON)
    assert response.status_code == 200
    body = response.json()
    assert (body["title"], body["content_version"]) == ("Novo", 2)
    assert body["description"] == draft.description
    assert body["evaluation_cancelled"] is False


@pytest.mark.parametrize(
    ("status", "cancelled"), [("PENDING", True), ("RUNNING", False), ("FAILED", False)]
)
def test_evaluation_cancelled_only_when_the_edit_cancels_a_request(user_client, status, cancelled):
    draft = IdeaFactory(author=user_client.user)
    AIEvaluationFactory(idea=draft, status=status)
    url = f"/api/v1/ideas/{draft.pk}"
    same = user_client.patch(url, {"title": draft.title}, JSON).json()
    assert (same["evaluation_cancelled"], same["content_version"]) == (False, 1)
    body = user_client.patch(url, {"description": "Outra."}, JSON).json()
    assert body["evaluation_cancelled"] is cancelled
    assert AIEvaluation.objects.exists() is not cancelled


def test_published_ideas_cannot_be_changed(user_client, lab_client):
    idea = published(author=user_client.user)
    url = f"/api/v1/ideas/{idea.pk}"
    assert code(user_client.patch(url, {"title": "x"}, JSON)) == (409, "not_editable")
    assert code(user_client.delete(url)) == (409, "not_editable")
    assert code(user_client.post(f"{url}/publish")) == (409, "invalid_transition")
    for response in (
        lab_client.patch(url, {"title": "x"}, JSON),
        lab_client.delete(url),
        lab_client.post(f"{url}/publish"),
    ):
        assert code(response) == (403, "forbidden")
    idea.refresh_from_db()
    assert (idea.status, idea.content_version) == ("IN_REVIEW", 1)


def test_delete(user_client):
    draft = IdeaFactory(author=user_client.user)
    response = user_client.delete(f"/api/v1/ideas/{draft.pk}")
    assert (response.status_code, response.content) == (204, b"")
    assert not Idea.objects.exists()


def test_publish(user_client):
    draft = IdeaFactory(author=user_client.user)
    body = user_client.post(f"/api/v1/ideas/{draft.pk}/publish").json()
    assert (body["status"], body["voting_open"], body["editable"]) == ("IN_REVIEW", True, False)
    assert body["published_at"]


def test_session_is_required(client):
    for path in ("/ideas", "/ideas/mine", f"/ideas/{uuid.uuid4()}"):
        assert client.get(f"/api/v1{path}").status_code == 401
    assert client.post("/api/v1/ideas", TEXT, JSON).status_code == 401
