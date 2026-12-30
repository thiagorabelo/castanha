"""`/dashboard/*` (T127; FR-025, FR-080 to FR-085, contracts/api.md "Painel da Gestão")."""

import pytest
from django.utils import timezone

from apps.accounts.models import RoleGrant
from apps.accounts.services import grant_role, revoke_role
from apps.ai_evaluation.schemas import DISCLAIMER
from apps.ideas.models import IdeaStatus
from tests.conftest import logged_in
from tests.factories import AIEvaluationFactory, IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db
S = IdeaStatus
ROUTES = ["/api/v1/dashboard/ranking", "/api/v1/dashboard/status-counts"]
PARTICIPATION = "/api/v1/dashboard/participation"


def code(response):
    return response.status_code, response.json()["code"]


@pytest.fixture(params=["management", "lab"])
def reader(request):
    return logged_in(UserFactory(**{request.param: True}))


# --- Access (FR-080) ----------------------------------------------------------------------------


@pytest.mark.parametrize("url", [*ROUTES, PARTICIPATION])
def test_the_dashboard_is_for_management_or_the_lab(reader, user_client, client, url):
    assert reader.get(url).status_code == 200
    assert code(user_client.get(url)) == (403, "forbidden")
    assert code(client.get(url)) == (401, "not_authenticated")


def test_the_dashboard_is_denied_from_the_request_after_the_revocation():
    """Quickstart, scenario 6, step 5: the next action after the revocation gets 403."""
    lab = UserFactory(lab=True)
    manager = UserFactory()
    grant_role(lab, manager, RoleGrant.Role.MANAGEMENT)
    client = logged_in(manager)
    assert client.get(ROUTES[0]).status_code == 200
    revoke_role(lab, manager, RoleGrant.Role.MANAGEMENT)
    assert code(client.get(ROUTES[0])) == (403, "forbidden")


def test_it_without_a_role_does_not_open_the_dashboard():
    client = logged_in(UserFactory(email="ti1@tre-pi.example"))
    assert code(client.get(ROUTES[0])) == (403, "forbidden")


# --- GET /dashboard/ranking ---------------------------------------------------------------------


def test_the_ranking_item_has_the_summary_and_the_ai_scores(management_client):
    idea = IdeaFactory(status=S.REVIEW_CLOSED, vote_count=2, vote_sum=9)
    AIEvaluationFactory(idea=idea, done=True, cost_score=4, feasibility_score=3, execution_score=0)
    body = management_client.get(ROUTES[0]).json()
    assert body["count"] == 1
    [item] = body["items"]
    assert item == {
        "id": str(idea.pk),
        "title": idea.title,
        "status": "REVIEW_CLOSED",
        "published_at": item["published_at"],
        "average": 4.5,
        "vote_count": 2,
        "author": {"id": str(idea.author.pk), "name": idea.author.full_name},
        "is_hidden": False,
        "ai": {"cost_score": 4, "feasibility_score": 3, "execution_score": 0},
        "ai_disclaimer": DISCLAIMER,
    }


def test_the_ai_suggestions_never_reach_the_dashboard(management_client):
    """FR-025: Management sees the scores only."""
    AIEvaluationFactory(idea=IdeaFactory(status=S.IN_REVIEW), done=True, suggestions="Segredo X1")
    response = management_client.get(ROUTES[0])
    assert "Segredo X1" not in response.content.decode()
    assert "suggestions" not in response.content.decode()


def test_without_a_done_evaluation_ai_is_null(management_client):
    AIEvaluationFactory(idea=IdeaFactory(status=S.IN_REVIEW))
    [item] = management_client.get(ROUTES[0]).json()["items"]
    assert item["ai"] is None
    assert item["ai_disclaimer"] == DISCLAIMER


def test_the_ranking_is_paginated_in_rating_order(management_client):
    low = IdeaFactory(status=S.IN_REVIEW, vote_count=1, vote_sum=2)
    high = IdeaFactory(status=S.IN_REVIEW, vote_count=1, vote_sum=5)
    IdeaFactory(status=S.IN_REVIEW, is_hidden=True, vote_count=1, vote_sum=5)
    IdeaFactory()
    first = management_client.get(ROUTES[0], {"limit": 1}).json()
    second = management_client.get(ROUTES[0], {"limit": 1, "offset": 1}).json()
    assert first["count"] == second["count"] == 2
    assert [first["items"][0]["id"], second["items"][0]["id"]] == [str(high.pk), str(low.pk)]


def test_the_lab_does_not_see_hidden_ideas_in_the_ranking(lab_client):
    IdeaFactory(status=S.IN_REVIEW, is_hidden=True)
    assert lab_client.get(ROUTES[0]).json()["count"] == 0


# --- GET /dashboard/status-counts ---------------------------------------------------------------


def test_status_counts(management_client):
    IdeaFactory(status=S.IN_REVIEW)
    IdeaFactory(status=S.PRIORITIZED)
    IdeaFactory(status=S.PRIORITIZED, is_hidden=True)
    IdeaFactory()
    body = management_client.get(ROUTES[1]).json()
    assert body == {
        "IN_REVIEW": 1,
        "REVIEW_CLOSED": 0,
        "SENT_TO_MANAGEMENT": 0,
        "PRIORITIZED": 1,
        "IN_EXECUTION": 0,
        "IMPLEMENTED": 0,
        "ARCHIVED": 0,
    }


# --- GET /dashboard/participation ---------------------------------------------------------------


def test_participation_defaults_to_the_current_year(management_client):
    IdeaFactory(status=S.IN_REVIEW, published_at=timezone.now())
    body = management_client.get(PARTICIPATION).json()
    assert body == {"ideas_published": 1, "votes": 0, "comments": 0, "distinct_participants": 1}


def test_participation_in_a_chosen_period(management_client):
    IdeaFactory(status=S.IN_REVIEW)
    body = management_client.get(PARTICIPATION, {"from": "2001-01-01", "to": "2001-12-31"}).json()
    assert body["ideas_published"] == 0


def test_a_missing_end_is_taken_from_the_year_of_the_other(management_client):
    IdeaFactory(status=S.IN_REVIEW)
    this_year = timezone.localdate().year
    for params in ({"from": "2001-06-01"}, {"to": "2001-06-30"}):
        assert management_client.get(PARTICIPATION, params).json()["ideas_published"] == 0
    for params in ({"from": f"{this_year}-01-01"}, {"to": f"{this_year}-12-31"}):
        assert management_client.get(PARTICIPATION, params).json()["ideas_published"] == 1


@pytest.mark.parametrize(
    "params",
    [
        {"from": "2026-05-01", "to": "2026-04-30"},
        {"from": "ontem"},
        {"to": "2026-13-01"},
    ],
)
def test_an_invalid_period_is_refused(management_client, params):
    assert code(management_client.get(PARTICIPATION, params)) == (422, "validation_error")
