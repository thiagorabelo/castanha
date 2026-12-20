"""Searching for the author finds nothing (T096; research R1, FR-060, SC-006)."""

import pytest

from apps.ideas.models import IdeaStatus
from tests.factories import IdeaFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def idea(secret_author):
    return IdeaFactory(
        author=secret_author,
        status=IdeaStatus.IN_REVIEW,
        title="Painel de filas",
        description="Mostra a espera.",
    )


QUERIES = [
    "Zenobia",
    "zenobia quaresma",
    "Quaresma Xavier",
    "Zenobia Quaresma Xavier",
    "zqxavier",
    "zqxav",
    "zqxavier@tre-pi.example",
    "zqxavier tre-pi.example",
    "sub-zq-9137",
]


@pytest.mark.parametrize("query", QUERIES)
def test_the_author_is_not_findable(outsider, idea, assert_anonymous, query):
    response = outsider.get("/api/v1/ideas", {"q": query})
    assert response.status_code == 200
    assert response.json()["count"] == 0
    assert_anonymous(response)


@pytest.mark.parametrize("query", QUERIES)
def test_not_even_the_lab_finds_an_idea_by_its_author(lab_client, idea, query):
    """The index has title and description only, for everyone."""
    assert lab_client.get("/api/v1/ideas", {"q": query}).json()["count"] == 0


@pytest.mark.parametrize("query", QUERIES)
def test_still_not_findable_once_the_author_is_revealed(outsider, idea, query):
    idea.status = IdeaStatus.PRIORITIZED
    idea.author_revealed = True
    idea.save()
    assert outsider.get("/api/v1/ideas", {"q": query}).json()["count"] == 0


def test_the_idea_is_found_by_its_text_without_revealing_the_author(
    outsider, idea, assert_anonymous
):
    response = outsider.get("/api/v1/ideas", {"q": "filas", "sort": "rating"})
    assert response.json()["count"] == 1
    assert response.json()["items"][0]["author"] is None
    assert_anonymous(response)


def test_the_search_vector_has_only_title_and_description(idea, attach):
    from apps.ideas.models import Idea

    attach(idea, original_name="proposta_zenobia.pdf")
    vector = Idea.objects.values_list("search_vector", flat=True).get(pk=idea.pk)
    for secret in ("zenobia", "quaresma", "zqxavier", "proposta"):
        assert secret not in vector.lower()


def test_comments_and_files_are_not_indexed(outsider, idea, attach):
    attach(idea, original_name="orcamentoconfidencial.pdf")
    assert outsider.get("/api/v1/ideas", {"q": "orcamentoconfidencial"}).json()["count"] == 0
