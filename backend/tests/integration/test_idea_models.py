"""Idea and StatusChange (T013; data-model.md)."""

import pytest
from django.contrib.postgres.search import SearchQuery
from django.db import IntegrityError, connection, transaction
from django.db.models import Value
from django.utils import timezone

from apps.ideas.models import Idea, IdeaStatus
from apps.ideas.search import fold_plural
from tests.factories import IdeaFactory, StatusChangeFactory

pytestmark = pytest.mark.django_db
S = IdeaStatus


@pytest.mark.parametrize(
    "fields",
    [
        {"status": S.DRAFT, "published_at": timezone.now()},
        {"status": S.IN_REVIEW, "published_at": None},
        {"status": S.DRAFT, "author_revealed": True},
        {"vote_count": -1, "vote_sum": -1},
        {"vote_count": 2, "vote_sum": 1},
        {"vote_count": 2, "vote_sum": 11},
        {"description": "x" * 10_001},
        {"description": " \n "},
        {"title": "   "},
    ],
)
def test_idea_checks(fields):
    with pytest.raises(IntegrityError), transaction.atomic():
        IdeaFactory(**fields)


def test_limits_are_accepted():
    IdeaFactory(description="é" * 10_000, title="t" * 150)
    IdeaFactory(status=S.IN_REVIEW, vote_count=2, vote_sum=10)


def test_average():
    assert IdeaFactory.build(vote_count=0, vote_sum=0).average is None
    assert IdeaFactory.build(vote_count=3, vote_sum=13).average == 4.3


@pytest.mark.parametrize("status", S.values)
def test_derived_rules(status):
    idea = IdeaFactory.build(status=status)
    assert idea.voting_open == (status == S.IN_REVIEW)
    assert idea.discussion_open == (
        status in {S.IN_REVIEW, S.REVIEW_CLOSED, S.SENT_TO_MANAGEMENT, S.PRIORITIZED}
    )
    assert idea.editable == (status == S.DRAFT)
    assert idea.in_catalog == (status != S.DRAFT)
    idea.is_hidden = True
    assert idea.in_catalog is False


def test_status_change_is_immutable_except_for_the_justification():
    change = StatusChangeFactory()
    change.justification = "Texto corrigido"
    change.save()
    change.refresh_from_db()
    assert change.justification == "Texto corrigido"

    change.to_status = S.ARCHIVED
    with pytest.raises(ValueError):
        change.save()
    with pytest.raises(ValueError):
        type(change).objects.update(to_status=S.ARCHIVED)
    change.refresh_from_db()
    assert change.to_status == S.REVIEW_CLOSED
    with pytest.raises(ValueError):
        change.delete()


@pytest.mark.parametrize("justification", [None, "", "  "])
def test_revert_requires_a_justification(justification):
    with pytest.raises(IntegrityError), transaction.atomic():
        StatusChangeFactory(is_revert=True, justification=justification)


def test_a_change_is_reverted_only_once():
    change = StatusChangeFactory()
    revert = {"is_revert": True, "reverts": change, "justification": "Engano"}
    StatusChangeFactory(idea=change.idea, **revert)
    with pytest.raises(IntegrityError), transaction.atomic():
        StatusChangeFactory(idea=change.idea, **revert)


def test_models_are_described_only_by_type_and_id():
    change = StatusChangeFactory(idea__title="Título secreto", justification="Maria")
    for obj in (change, change.idea, change.actor):
        assert str(obj.pk) in str(obj)
        assert "secreto" not in str(obj) and "Maria" not in str(obj)
    assert change.actor.full_name not in str(change.actor)


def lexemes(text):
    with connection.cursor() as cursor:
        cursor.execute("SELECT tsvector_to_array(to_tsvector('pt_unaccent', %s))", [text])
        return cursor.fetchone()[0]


def test_pt_unaccent_ignores_case_and_accents():
    assert lexemes("Inovação") == lexemes("INOVACAO")
    assert lexemes("ideias") == lexemes("Ideia")
    assert lexemes("de para o") == []


def found(text):
    query = SearchQuery(fold_plural(Value(text)), config="pt_unaccent")
    return list(Idea.objects.filter(search_vector=query))


@pytest.mark.parametrize(
    "words",
    [
        ("Inovação", "inovações", "inovacao", "INOVACOES", "INOVAÇÕES"),
        ("gestão", "Gestões", "gestao", "gestoes"),
        ("Góes", "goes"),
        ("órgão", "órgãos", "orgaos"),
        ("ideia", "ideias"),
    ],
)
def test_singular_and_plural_find_each_other(words):
    ideas = {IdeaFactory(title=word, description="x") for word in words}
    for word in words:
        assert set(found(word)) == ideas


def test_search_vector_follows_title_and_description():
    idea = IdeaFactory(
        title="Gestão de filas", description="Atendimento rápido", status=S.IN_REVIEW
    )
    assert found("gestao") == found("RAPIDO") == [idea]
    idea.title = "Painel digital"
    idea.save()
    assert found("gestao") == []
    assert found("painel") == [idea]


def test_search_vector_never_contains_the_author():
    idea = IdeaFactory(author__full_name="Zoroastra", author__username="zoroastra")
    vector = Idea.objects.values_list("search_vector", flat=True).get(pk=idea.pk)
    assert "zoro" not in vector


def test_indexes_of_the_data_model_exist():
    with connection.cursor() as cursor:
        cursor.execute("SELECT indexdef FROM pg_indexes WHERE tablename = 'ideas_idea'")
        definitions = " ".join(row[0] for row in cursor.fetchall())
    assert "USING gin (search_vector)" in definitions
    assert "(status, is_hidden, published_at DESC)" in definitions
    assert "(author_id, created_at DESC)" in definitions
    assert "NULLIF(vote_count, 0)" in definitions and "NULLS LAST" in definitions
