"""ai_evaluation/0003: the first version and the evaluations that already exist (R305)."""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from apps.ai_evaluation.models import AIEvaluation, PromptVersion
from tests.factories import AIEvaluationFactory
from tests.support.prompts import initial_text

BEFORE = [("ai_evaluation", "0002_alter_aievaluation_options_and_more")]


def migrate(targets=None):
    executor = MigrationExecutor(connection)
    executor.migrate(targets or executor.loader.graph.leaf_nodes())


@pytest.fixture
def migrations(transactional_db):
    yield
    migrate()  # whatever happens, the next test finds the last migration


def test_existing_evaluations_get_the_first_version_by_status(migrations):
    now = timezone.now()
    used = [
        AIEvaluationFactory(done=True, started_at=now),
        AIEvaluationFactory(status="RUNNING", started_at=now, attempts=1),
        AIEvaluationFactory(status="FAILED", started_at=now, failure_reason="http_400"),
        # `postpone` clears `started_at` before marking this failure.
        AIEvaluationFactory(status="FAILED", started_at=None, failure_reason="timeout"),
    ]
    waiting = [
        AIEvaluationFactory(status="PENDING"),
        AIEvaluationFactory(status="PENDING", attempts=2),
    ]

    migrate(BEFORE)
    assert PromptVersion._meta.db_table not in connection.introspection.table_names()
    migrate()

    version = PromptVersion.objects.get()
    assert (version.number, version.is_active, version.author) == (1, True, None)
    assert version.text == initial_text()
    versions = dict(AIEvaluation.objects.values_list("pk", "prompt_version_id"))
    assert versions == {item.pk: 1 for item in used} | {item.pk: None for item in waiting}

    assert PromptVersion.objects.create(text="Outro").number > 1
