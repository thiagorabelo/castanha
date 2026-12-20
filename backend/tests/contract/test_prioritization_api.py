"""Prioritization by Management on POST /ideas/{id}/transitions (T127; FR-086, FR-087).

`as_role` and `can_prioritize` (contracts/api.md, "Curadoria e moderação" and the schemas).
"""

import pytest

from apps.ideas.lifecycle import transition
from apps.ideas.models import ActorRole, IdeaStatus, StatusChange
from tests.conftest import logged_in
from tests.factories import IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db
JSON = "application/json"
S = IdeaStatus
PRIORITIZABLE = [S.IN_REVIEW, S.REVIEW_CLOSED, S.SENT_TO_MANAGEMENT]
NOT_PRIORITIZABLE = [S.PRIORITIZED, S.IN_EXECUTION, S.IMPLEMENTED, S.ARCHIVED]


def code(response):
    return response.status_code, response.json()["code"]


def published(**fields):
    idea = IdeaFactory(**fields)
    transition(idea, S.IN_REVIEW, idea.author, ActorRole.AUTHOR)
    return idea


def prioritize(client, idea, as_role=None):
    body = {"to_status": "PRIORITIZED"}
    if as_role:
        body["as_role"] = as_role
    return client.post(f"/api/v1/ideas/{idea.pk}/transitions", body, JSON)


def detail(client, idea):
    return client.get(f"/api/v1/ideas/{idea.pk}").json()


# --- POST /ideas/{id}/transitions by Management ------------------------------------------------


def test_management_prioritizes_an_idea_in_review(management_client):
    idea = published()
    response = prioritize(management_client, idea)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "PRIORITIZED" and body["voting_open"] is False
    assert body["author"] == {"id": str(idea.author.pk), "name": idea.author.full_name}
    assert body["can_prioritize"] is False
    change = StatusChange.objects.get(to_status=S.PRIORITIZED)
    assert (change.actor_role, change.actor_is_author) == (ActorRole.MANAGEMENT, False)


@pytest.mark.parametrize("origin", NOT_PRIORITIZABLE)
def test_other_statuses_cannot_be_prioritized(management_client, origin):
    assert code(prioritize(management_client, IdeaFactory(status=origin))) == (
        409,
        "invalid_transition",
    )


@pytest.mark.parametrize("target", ["REVIEW_CLOSED", "SENT_TO_MANAGEMENT", "ARCHIVED"])
def test_management_makes_no_other_change(management_client, target):
    idea = IdeaFactory(status=S.REVIEW_CLOSED)
    response = management_client.post(
        f"/api/v1/ideas/{idea.pk}/transitions", {"to_status": target}, JSON
    )
    assert response.status_code in (403, 409)
    idea.refresh_from_db()
    assert idea.status == S.REVIEW_CLOSED


def test_a_hidden_idea_is_not_prioritized(management_client):
    """Management does not see hidden ideas: it learns nothing about them."""
    idea = IdeaFactory(status=S.REVIEW_CLOSED, is_hidden=True)
    assert code(prioritize(management_client, idea)) == (404, "not_found")


def test_a_hidden_idea_is_not_prioritized_by_someone_with_both_roles():
    idea = IdeaFactory(status=S.REVIEW_CLOSED, is_hidden=True)
    client = logged_in(UserFactory(lab=True, management=True))
    assert code(prioritize(client, idea, "MANAGEMENT")) == (409, "idea_hidden")


def test_a_server_cannot_prioritize(user_client):
    assert code(prioritize(user_client, published())) == (403, "forbidden")


def test_management_prioritizes_its_own_idea():
    """Quickstart, scenario 6, step 6: the history says the author did it (FR-086)."""
    manager = UserFactory(management=True)
    idea = published(author=manager)
    assert prioritize(logged_in(manager), idea).status_code == 200
    change = StatusChange.objects.get(to_status=S.PRIORITIZED)
    assert change.actor_is_author and change.actor_role == ActorRole.MANAGEMENT


def test_after_the_revocation_the_next_action_is_refused():
    manager = UserFactory(management=True)
    client = logged_in(manager)
    idea = published()
    assert detail(client, idea)["can_prioritize"] is True
    manager.is_management = False
    manager.save(update_fields=["is_management"])
    assert code(prioritize(client, idea)) == (403, "forbidden")


# --- as_role -----------------------------------------------------------------------------------


@pytest.fixture
def both():
    return logged_in(UserFactory(lab=True, management=True))


def test_both_roles_prioritize_from_review_as_management(both):
    idea = published()
    assert prioritize(both, idea).status_code == 200
    assert StatusChange.objects.get(to_status=S.PRIORITIZED).actor_role == ActorRole.MANAGEMENT


def test_both_roles_prioritizing_from_review_as_lab_is_refused(both):
    assert code(prioritize(both, published(), "LAB")) == (403, "forbidden")


@pytest.mark.parametrize("role", ["LAB", "MANAGEMENT"])
def test_as_role_is_the_role_recorded(both, role):
    idea = IdeaFactory(status=S.SENT_TO_MANAGEMENT)
    assert prioritize(both, idea, role).status_code == 200
    assert StatusChange.objects.get().actor_role == role


def test_without_as_role_both_roles_act_as_lab(both):
    idea = IdeaFactory(status=S.SENT_TO_MANAGEMENT)
    assert prioritize(both, idea).status_code == 200
    assert StatusChange.objects.get().actor_role == ActorRole.LAB


@pytest.mark.parametrize(
    ("flags", "role"), [({"lab": True}, "MANAGEMENT"), ({"management": True}, "LAB")]
)
def test_a_role_not_held_is_refused(flags, role):
    client = logged_in(UserFactory(**flags))
    idea = IdeaFactory(status=S.SENT_TO_MANAGEMENT)
    assert code(prioritize(client, idea, role)) == (403, "forbidden")
    assert not StatusChange.objects.exists()


@pytest.mark.parametrize("role", ["AUTHOR", "ADMIN", ""])
def test_as_role_accepts_only_lab_or_management(both, role):
    idea = IdeaFactory(status=S.SENT_TO_MANAGEMENT)
    body = {"to_status": "PRIORITIZED", "as_role": role}
    response = both.post(f"/api/v1/ideas/{idea.pk}/transitions", body, JSON)
    assert code(response) == (422, "validation_error")


# --- can_prioritize in the detail --------------------------------------------------------------


@pytest.mark.parametrize("origin", PRIORITIZABLE + NOT_PRIORITIZABLE)
def test_can_prioritize_follows_the_status(management_client, origin):
    idea = IdeaFactory(status=origin)
    assert detail(management_client, idea)["can_prioritize"] is (origin in PRIORITIZABLE)


@pytest.mark.parametrize("flags", [{}, {"lab": True}])
def test_can_prioritize_is_false_without_management(flags):
    client = logged_in(UserFactory(**flags))
    assert detail(client, IdeaFactory(status=S.REVIEW_CLOSED))["can_prioritize"] is False


def test_management_gets_no_lab_actions(management_client):
    body = detail(management_client, published())
    assert (body["allowed_transitions"], body["can_revert"]) == ([], False)
