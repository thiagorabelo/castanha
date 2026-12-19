"""Catalog: `q`, `status`, `sort` and `include_hidden` of GET /ideas (T095; FR-050 to FR-053)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.ideas.models import IdeaStatus
from tests.factories import IdeaFactory

pytestmark = pytest.mark.django_db
URL = "/api/v1/ideas"


def published(status=IdeaStatus.IN_REVIEW, days_ago=0, **fields):
    fields.setdefault("published_at", timezone.now() - timedelta(days=days_ago))
    return IdeaFactory(status=status, **fields)


def ids(client, **params):
    response = client.get(URL, params)
    assert response.status_code == 200, response.content
    return [item["id"] for item in response.json()["items"]]


def pks(*ideas):
    return [str(idea.pk) for idea in ideas]


def test_default_order_is_newest_first(user_client):
    old, new = published(days_ago=3), published(days_ago=1)
    assert ids(user_client) == pks(new, old)
    assert ids(user_client, sort="published") == pks(new, old)


def test_sort_by_rating_uses_the_average(user_client):
    low = published(vote_count=2, vote_sum=6)  # 3.0
    high = published(vote_count=2, vote_sum=9)  # 4.5
    assert ids(user_client, sort="rating") == pks(high, low)


def test_a_tie_in_the_average_goes_to_more_votes(user_client):
    few = published(vote_count=2, vote_sum=8)  # 4.0
    many = published(vote_count=10, vote_sum=40)  # 4.0
    assert ids(user_client, sort="rating") == pks(many, few)


def test_a_full_tie_goes_to_the_newest(user_client):
    old = published(days_ago=2, vote_count=2, vote_sum=8)
    new = published(days_ago=1, vote_count=2, vote_sum=8)
    assert ids(user_client, sort="rating") == pks(new, old)


def test_ideas_without_votes_come_last(user_client):
    newest_without = published(days_ago=0)
    voted = published(days_ago=5, vote_count=1, vote_sum=1)
    older_without = published(days_ago=2)
    assert ids(user_client, sort="rating") == pks(voted, newest_without, older_without)


def test_the_average_is_not_rounded_before_ordering(user_client):
    """4.33 loses to 4.34 although both show as 4.3."""
    lower = published(vote_count=3, vote_sum=13)
    higher = published(vote_count=50, vote_sum=217)
    assert ids(user_client, sort="rating") == pks(higher, lower)


def test_filter_by_status(user_client):
    review = published()
    prioritized = published(status=IdeaStatus.PRIORITIZED)
    published(status=IdeaStatus.ARCHIVED)
    assert ids(user_client, status="PRIORITIZED") == pks(prioritized)
    assert ids(user_client, status="IN_REVIEW") == pks(review)


def test_filter_search_and_order_together(user_client):
    best = published(title="Fila digital", status=IdeaStatus.PRIORITIZED, vote_count=1, vote_sum=5)
    worse = published(title="Fila física", status=IdeaStatus.PRIORITIZED, vote_count=1, vote_sum=2)
    published(title="Fila outra", status=IdeaStatus.IN_REVIEW, vote_count=1, vote_sum=5)
    published(title="Sem relação", status=IdeaStatus.PRIORITIZED)
    assert ids(user_client, q="fila", status="PRIORITIZED", sort="rating") == pks(best, worse)


@pytest.mark.parametrize(
    "params",
    [
        {"status": "DRAFT"},
        {"status": "NOPE"},
        {"sort": "relevance"},
        {"sort": "-rating"},
        {"q": "x" * 201},
        {"include_hidden": "maybe"},
    ],
)
def test_invalid_parameters(user_client, params):
    published()
    response = user_client.get(URL, params)
    assert (response.status_code, response.json()["code"]) == (422, "validation_error")


def test_q_accepts_up_to_200_characters(user_client):
    assert user_client.get(URL, {"q": "x" * 200}).status_code == 200


def test_drafts_and_hidden_ideas_are_absent(user_client):
    visible = published()
    IdeaFactory(author=user_client.user)  # the person's own draft
    IdeaFactory()
    hidden = published(is_hidden=True)
    own_hidden = published(is_hidden=True, author=user_client.user)
    assert ids(user_client) == pks(visible)
    assert ids(user_client, include_hidden="false") == pks(visible)
    assert str(hidden.pk) not in ids(user_client, q="ideia")
    assert str(own_hidden.pk) not in ids(user_client, sort="rating")


def test_include_hidden_is_for_the_lab_only(lab_client):
    visible = published(days_ago=1)
    hidden = published(is_hidden=True, days_ago=0)
    assert ids(lab_client) == pks(visible)
    assert ids(lab_client, include_hidden="true") == pks(hidden, visible)


def test_include_hidden_never_adds_drafts(lab_client):
    IdeaFactory()
    hidden = published(is_hidden=True)
    assert ids(lab_client, include_hidden="true") == pks(hidden)


@pytest.mark.parametrize("who", ["user_client", "management_client", "emergency_client"])
def test_include_hidden_is_refused_to_everyone_else(request, who):
    client = request.getfixturevalue(who)
    published(is_hidden=True)
    response = client.get(URL, {"include_hidden": "true"})
    assert (response.status_code, response.json()["code"]) == (403, "forbidden")


def test_include_hidden_false_is_fine_for_everyone(user_client):
    assert user_client.get(URL, {"include_hidden": "false"}).status_code == 200


def test_no_results_is_an_empty_page(user_client):
    published(title="Algo")
    body = user_client.get(URL, {"q": "inexistente"}).json()
    assert (body["count"], body["items"]) == (0, [])


def test_pagination_keeps_the_order_and_the_filters(user_client):
    ideas = [published(days_ago=n, vote_count=1, vote_sum=5 - n) for n in range(4)]
    published(status=IdeaStatus.ARCHIVED)
    params = {"status": "IN_REVIEW", "sort": "rating", "limit": 2}
    first = user_client.get(URL, {**params, "offset": 0}).json()
    second = user_client.get(URL, {**params, "offset": 2}).json()
    assert first["count"] == second["count"] == 4
    assert [i["id"] for i in first["items"] + second["items"]] == pks(*ideas)


def test_requires_login(client):
    assert client.get(URL, {"q": "x"}).status_code == 401
