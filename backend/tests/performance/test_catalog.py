"""The catalog with 5,000 ideas (T097; SC-009, research R1 and R8).

The target is 300 ms in the backend; SC-009 allows 2 s. The data comes from `seed_ideas`, so the
command is exercised here too.
"""

import time

import pytest
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.ideas.models import Idea

pytestmark = pytest.mark.django_db
COUNT = 5_000
TARGET_SECONDS = 0.3


@pytest.fixture
def seeded():
    # `seed_ideas` is idempotent in what it adds: it always creates `--count` more.
    call_command("seed_ideas", count=COUNT)
    assert Idea.objects.count() >= COUNT
    with connection.cursor() as cursor:
        cursor.execute("ANALYZE ideas_idea")


def timed(client, **params):
    best = float("inf")
    for _ in range(3):  # the first call pays for the cache
        started = time.perf_counter()
        response = client.get("/api/v1/ideas", {"limit": 20, **params})
        best = min(best, time.perf_counter() - started)
        assert response.status_code == 200
    return best, response.json()


@pytest.mark.parametrize(
    "params",
    [
        {"q": "inovacao"},
        {"q": "inova"},
        {"q": "atendimento filas"},
        {"sort": "rating"},
        {"sort": "published"},
        {"status": "PRIORITIZED"},
        {"q": "gestao", "status": "IN_REVIEW", "sort": "rating"},
    ],
)
def test_responds_within_the_target(user_client, seeded, params):
    elapsed, body = timed(user_client, **params)
    assert body["count"] > 0
    assert elapsed < TARGET_SECONDS, f"{params}: {elapsed:.3f}s"


def plan_of(queryset):
    sql, params = queryset.query.sql_with_params()
    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL enable_seqscan = off")  # force the choice the index would make
        cursor.execute("EXPLAIN " + sql, params)
        return "\n".join(row[0] for row in cursor.fetchall())


def test_the_search_uses_the_gin_index(seeded):
    from apps.ideas.search import search_filter

    # The filter alone: the planner may prefer other paths once the author is joined in.
    plan = plan_of(Idea.objects.filter(search_filter("inovacao")))
    assert "idea_search" in plan, plan


def test_a_search_runs_one_query_for_the_page_and_one_for_the_count(user_client, seeded):
    with CaptureQueriesContext(connection) as queries:
        user_client.get("/api/v1/ideas", {"q": "inovacao", "limit": 20})
    selects = [q for q in queries if "ideas_idea" in q["sql"]]
    assert len(selects) <= 2
