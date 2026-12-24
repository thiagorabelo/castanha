"""Full-text search of the catalog (T094; research R1, FR-051)."""

import pytest
from django.db import connection

from apps.ideas.models import IdeaStatus
from tests.factories import IdeaFactory

pytestmark = pytest.mark.django_db


def published(title, description="Texto qualquer.", **fields):
    return IdeaFactory(title=title, description=description, status=IdeaStatus.IN_REVIEW, **fields)


def search(client, text, **params):
    response = client.get("/api/v1/ideas", {"q": text, **params})
    assert response.status_code == 200, response.content
    return {item["title"] for item in response.json()["items"]}


@pytest.fixture
def catalog():
    published("Inovação no atendimento")
    published("INOVAÇÕES digitais")
    published("Gestão de filas")
    published("Café da manhã", "Uma descrição sobre reuniões e relatórios.")


@pytest.mark.parametrize("text", ["inovacao", "INOVAÇÃO", "Inovação", "inovacoes", "INOVAÇÕES"])
def test_ignores_case_accents_and_plural(user_client, catalog, text):
    assert search(user_client, text) == {"Inovação no atendimento", "INOVAÇÕES digitais"}


@pytest.mark.parametrize("text", ["inova", "INOVA", "inovac"])
def test_prefix(user_client, catalog, text):
    assert search(user_client, text) == {"Inovação no atendimento", "INOVAÇÕES digitais"}


def test_every_word_must_match(user_client, catalog):
    published("Fila de espera", "O atendimento das filas.")
    assert search(user_client, "filas atendimento") == {"Fila de espera"}
    assert search(user_client, "atendimento filas") == {"Fila de espera"}


def test_stemming_relates_singular_and_plural(user_client):
    published("Uma ideia boa")
    assert search(user_client, "ideias") == {"Uma ideia boa"}


def test_finds_words_of_the_description(user_client, catalog):
    assert search(user_client, "relatorios") == {"Café da manhã"}
    assert search(user_client, "reunioes") == {"Café da manhã"}


def test_accents_in_the_stored_text_do_not_matter(user_client):
    published("Cafe sem acento")
    assert search(user_client, "café") == {"Cafe sem acento"}


def test_nothing_found(user_client, catalog):
    assert search(user_client, "zzzxyz") == set()


@pytest.mark.parametrize("text", ["de", "de da o a"])
def test_only_stopwords_find_nothing(user_client, catalog, text):
    assert search(user_client, text) == set()


@pytest.mark.parametrize("text", ["", "   "])
def test_a_blank_text_is_no_search(user_client, catalog, text):
    assert len(search(user_client, text)) == 4


@pytest.mark.parametrize(
    "text",
    [
        "&",
        "|",
        "!",
        ":*",
        "(",
        ")",
        "<->",
        "a & | b",
        "'",
        "\\",
        "inova:*",
        "!inovacao",
        "inovacao & ! (",
        "'; DROP TABLE ideas_idea; --",
        "inovação\x00",
    ],
)
def test_special_characters_never_break_the_query(user_client, catalog, text):
    response = user_client.get("/api/v1/ideas", {"q": text})
    assert response.status_code == 200


def test_operators_are_not_interpreted(user_client, catalog):
    """`|` must not become an OR, nor `!` a NOT."""
    assert search(user_client, "inovacao | filas") == set()
    assert search(user_client, "!inovacao") == {"Inovação no atendimento", "INOVAÇÕES digitais"}


def test_special_characters_around_words_are_dropped(user_client, catalog):
    assert search(user_client, "(inovação)") == {"Inovação no atendimento", "INOVAÇÕES digitais"}
    assert search(user_client, "inova:*") == {"Inovação no atendimento", "INOVAÇÕES digitais"}


def test_the_input_is_always_a_parameter(user_client, catalog):
    sql = []
    with connection.execute_wrapper(
        lambda execute, query, *rest: sql.append(query) or execute(query, *rest)
    ):
        search(user_client, "inovacao' OR '1'='1")
    assert sql
    assert not any("OR '1'='1" in query for query in sql)


def test_drops_ideas_that_are_not_in_the_catalog(user_client):
    IdeaFactory(title="Rascunho secreto")
    published("Oculta", is_hidden=True)
    assert search(user_client, "rascunho") == set()
    assert search(user_client, "oculta") == set()


def test_the_index_follows_edits(user_client):
    idea = published("Titulo antigo")
    idea.title = "Titulo novo"
    idea.save()
    assert search(user_client, "antigo") == set()
    assert search(user_client, "novo") == {"Titulo novo"}
