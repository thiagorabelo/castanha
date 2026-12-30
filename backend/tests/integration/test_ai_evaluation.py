"""The whole AI flow with the real Agno against the ai-stub (T047)."""

from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.ai_evaluation import services, tasks
from apps.ai_evaluation.models import AIEvaluation, PromptVersion
from apps.ideas.models import IdeaStatus
from apps.ideas.services import delete_idea, publish_idea, update_idea
from apps.notifications.models import Notification
from config.errors import DomainError
from tests.conftest import logged_in
from tests.factories import AIEvaluationFactory, IdeaFactory, UserFactory
from tests.fixtures import files
from tests.support.ai import clear_last_request, last_request, use_stub

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _stub(settings):
    use_stub(settings)
    clear_last_request()


@pytest.fixture(autouse=True)
def queue(monkeypatch):
    """Records what is queued as (id, delay) instead of using the broker."""
    queued = []
    monkeypatch.setattr(
        tasks.evaluate_idea,
        "apply_async",
        lambda args, countdown=0, **kw: queued.append((args[0], countdown)),
    )
    return queued


def ask(idea):
    return services.request_evaluation(idea.author, idea)[0]


def run(evaluation, times=1):
    for _ in range(times):
        tasks.evaluate_idea(str(evaluation.pk))
    evaluation.refresh_from_db()
    return evaluation


def age(evaluation, **fields):
    AIEvaluation.objects.filter(pk=evaluation.pk).update(
        **{name: timezone.now() - delta for name, delta in fields.items()}
    )


def test_done(attach):
    idea = IdeaFactory(title="Painel de filas")
    attach(idea, files.MP4, kind="VIDEO", mime_type="video/mp4", display_name="anexo-1.mp4")
    evaluation = run(ask(idea))
    assert evaluation.status == "DONE"
    for score in (evaluation.cost_score, evaluation.feasibility_score, evaluation.execution_score):
        assert 0 <= score <= 5
    assert evaluation.suggestions
    assert evaluation.skipped_attachments == ["anexo-1.mp4"]
    assert evaluation.model_name == "stub-model"
    assert evaluation.completed_at and evaluation.attempts == 1
    email = Notification.objects.get()
    assert (email.recipient, email.reason) == (idea.author, "AI_EVALUATION_READY")
    assert "Painel de filas" in email.subject
    assert "orientação" in email.body_text and "IA" in email.body_text
    assert f"/ideias/{idea.pk}" in email.body_text
    assert evaluation.suggestions not in email.body_text


@pytest.mark.django_db(transaction=True)
def test_queued_only_after_the_commit(queue):
    idea = IdeaFactory()
    with transaction.atomic():
        evaluation = ask(idea)
        assert queue == []
    assert queue == [(str(evaluation.pk), 0)]


@pytest.mark.parametrize(
    ("marker", "reason"), [("[ai:fail]", "http_400"), ("[ai:invalid]", "invalid_response")]
)
def test_permanent_failures(queue, marker, reason):
    evaluation = run(ask(IdeaFactory(title=marker)))
    assert (evaluation.status, evaluation.failure_reason) == ("FAILED", reason)
    assert evaluation.completed_at and evaluation.cost_score is None
    assert queue == [] and not Notification.objects.exists()


def test_failure_never_touches_the_idea():
    idea = IdeaFactory(title="[ai:fail]", status=IdeaStatus.IN_REVIEW)
    AIEvaluationFactory(idea=idea, status="FAILED")
    run(ask(idea))
    before = (idea.status, idea.is_hidden, idea.content_version, idea.published_at)
    idea.refresh_from_db()
    assert (idea.status, idea.is_hidden, idea.content_version, idea.published_at) == before


def test_unavailable_keeps_waiting_beyond_the_attempts(queue):
    """A cycle has AI_MAX_ATTEMPTS attempts; the periodic job starts the next one, forever."""
    evaluation = ask(IdeaFactory(title="[ai:unavailable]"))
    for cycle in range(1, 5):
        with TestCase.captureOnCommitCallbacks(execute=True):
            run(evaluation, times=3)
        assert (evaluation.status, evaluation.attempts) == ("PENDING", 3)
        assert evaluation.started_at is None and evaluation.timeout_cycles == 0
        delays = [delay for _, delay in queue]
        assert len(delays) == 2 and 0 < delays[0] < delays[1] <= 300
        clear_last_request()
        run(evaluation)  # nothing else happens in this cycle
        assert evaluation.attempts == 3 and last_request() is None

        tasks.resume_stalled_evaluations()
        assert len(queue) == 2  # not old enough
        age(evaluation, queued_at=timedelta(minutes=11))
        queue.clear()
        tasks.resume_stalled_evaluations()
        assert queue == [(str(evaluation.pk), 0)], cycle
        queue.clear()
        evaluation.refresh_from_db()
        assert evaluation.attempts == 0
        assert evaluation.queued_at > timezone.now() - timedelta(minutes=1)

    evaluation.idea.title = "Voltou"
    evaluation.idea.save()
    assert run(evaluation).status == "DONE"


def test_unreachable_server_is_transient(settings):
    settings.LITELLM_BASE_URL = "http://127.0.0.1:9"
    assert run(ask(IdeaFactory())).status == "PENDING"


class TestTimeouts:
    @pytest.fixture(autouse=True)
    def _impatient(self, settings):
        settings.AI_TIMEOUT_SECONDS = 0.2
        settings.AI_MAX_ATTEMPTS = 1

    def cycle(self, evaluation):
        AIEvaluation.objects.filter(pk=evaluation.pk).update(attempts=0)
        return run(evaluation)

    def test_fails_after_three_cycles_while_other_ideas_are_answered(self):
        evaluation = ask(IdeaFactory(title="[ai:slow]"))
        AIEvaluationFactory(done=True)
        for cycles in (1, 2):
            self.cycle(evaluation)
            assert (evaluation.status, evaluation.timeout_cycles) == ("PENDING", cycles)
        self.cycle(evaluation)
        assert (evaluation.status, evaluation.failure_reason) == ("FAILED", "timeout")

    def test_does_not_count_when_the_ai_may_be_down(self):
        evaluation = ask(IdeaFactory(title="[ai:slow]"))
        AIEvaluationFactory(done=True, completed_at=timezone.now() - timedelta(minutes=11))
        AIEvaluationFactory(done=True, idea=evaluation.idea)  # the same idea proves nothing
        for _ in range(4):
            self.cycle(evaluation)
        assert (evaluation.status, evaluation.timeout_cycles) == ("PENDING", 0)

    def test_another_kind_of_failure_starts_over(self):
        evaluation = ask(IdeaFactory(title="[ai:slow]"))
        AIEvaluationFactory(done=True)
        self.cycle(evaluation)
        evaluation.idea.title = "[ai:unavailable]"
        evaluation.idea.save()
        self.cycle(evaluation)
        assert (evaluation.status, evaluation.timeout_cycles) == ("PENDING", 0)

    def test_only_the_last_attempt_of_the_cycle_counts(self, settings):
        settings.AI_MAX_ATTEMPTS = 2
        evaluation = ask(IdeaFactory(title="[ai:slow]"))
        AIEvaluationFactory(done=True)
        assert run(evaluation).timeout_cycles == 0
        assert run(evaluation).timeout_cycles == 1


def test_repeated_entries_in_the_queue_have_no_effect():
    evaluation = run(ask(IdeaFactory()), times=3)
    assert evaluation.attempts == 1 and Notification.objects.count() == 1
    running = AIEvaluationFactory(status="RUNNING", started_at=timezone.now())
    assert run(running).status == "RUNNING"
    tasks.evaluate_idea("00000000-0000-0000-0000-000000000000")


def test_interrupted_run_is_resumed(queue):
    recent = AIEvaluationFactory(status="RUNNING", started_at=timezone.now())
    stuck = AIEvaluationFactory(
        status="RUNNING",
        started_at=timezone.now() - timedelta(minutes=11),
        attempts=2,
        timeout_cycles=1,
    )
    tasks.resume_stalled_evaluations()
    assert queue == [(str(stuck.pk), 0)]
    stuck.refresh_from_db()
    recent.refresh_from_db()
    assert (stuck.status, stuck.attempts, stuck.started_at) == ("PENDING", 0, None)
    assert stuck.timeout_cycles == 1 and recent.status == "RUNNING"


def test_late_result_is_discarded(monkeypatch):
    """Another run took over while the first was waiting for the answer."""
    evaluation = ask(IdeaFactory())
    from apps.ai_evaluation import client

    real = client.evaluate

    def slow(payload, prompt_text):
        result = real(payload, prompt_text)
        AIEvaluation.objects.filter(pk=evaluation.pk).update(started_at=timezone.now())
        return result

    monkeypatch.setattr(client, "evaluate", slow)
    run(evaluation)
    assert (evaluation.status, evaluation.suggestions) == ("RUNNING", "")
    assert not Notification.objects.exists()


def test_edit_before_the_start_cancels_the_request(attach):
    idea = IdeaFactory()
    evaluation = ask(idea)
    assert update_idea(idea.author, idea, title="Outro") is True
    tasks.evaluate_idea(str(evaluation.pk))
    assert last_request() is None and not AIEvaluation.objects.exists()


def test_changed_content_is_never_sent_even_if_the_request_survived():
    """E.g. the text was edited during an attempt that ended in a transient failure."""
    idea = IdeaFactory()
    evaluation = ask(idea)
    type(idea).objects.filter(pk=idea.pk).update(content_version=2)
    tasks.evaluate_idea(str(evaluation.pk))
    assert last_request() is None and not AIEvaluation.objects.exists()


def test_attachment_change_before_the_start_cancels_the_request(attach):
    from apps.attachments.services import delete_attachment

    idea = IdeaFactory()
    attachment = attach(idea)
    evaluation = ask(idea)
    assert delete_attachment(idea.author, idea, attachment.pk) is True
    tasks.evaluate_idea(str(evaluation.pk))
    assert last_request() is None and not AIEvaluation.objects.exists()


def test_edit_during_the_evaluation_makes_it_outdated(monkeypatch):
    from apps.ai_evaluation import client

    idea = IdeaFactory()
    real = client.evaluate

    def edited_meanwhile(payload, prompt_text):
        assert update_idea(idea.author, idea, title="Outro") is False
        return real(payload, prompt_text)

    monkeypatch.setattr(client, "evaluate", edited_meanwhile)
    evaluation = run(ask(idea))
    assert evaluation.status == "DONE"
    assert AIEvaluation.objects.get().outdated


def test_one_at_a_time():
    idea = IdeaFactory()
    first, created = services.request_evaluation(idea.author, idea)
    again, created_again = services.request_evaluation(idea.author, idea)
    assert (first, created, created_again) == (again, True, False)
    with pytest.raises(IntegrityError), transaction.atomic():
        AIEvaluationFactory(idea=idea, status="RUNNING")


def test_finishes_after_the_publication():
    idea = IdeaFactory()
    evaluation = ask(idea)
    publish_idea(idea.author, idea)
    assert run(evaluation).status == "DONE"
    assert Notification.objects.get().recipient == idea.author


def test_retry_after_the_publication_only_when_it_failed():
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW)
    with pytest.raises(DomainError, match="evaluation_not_allowed"):
        ask(idea)
    AIEvaluationFactory(idea=idea, status="FAILED")
    assert ask(idea).status == "PENDING"


def test_draft_deleted_during_the_evaluation(monkeypatch):
    from apps.ai_evaluation import client

    idea = IdeaFactory()
    evaluation = ask(idea)
    real = client.evaluate

    def deleted_meanwhile(payload, prompt_text):
        delete_idea(idea.author, idea)
        return real(payload, prompt_text)

    monkeypatch.setattr(client, "evaluate", deleted_meanwhile)
    tasks.evaluate_idea(str(evaluation.pk))
    assert not AIEvaluation.objects.exists() and not Notification.objects.exists()


def test_switched_off(settings, queue):
    settings.AI_ENABLED = False
    evaluation = run(ask(IdeaFactory()))
    assert (evaluation.status, evaluation.attempts) == ("PENDING", 0)
    age(evaluation, queued_at=timedelta(days=3))
    tasks.resume_stalled_evaluations()
    assert queue == [] and last_request() is None

    settings.AI_ENABLED = True
    tasks.resume_stalled_evaluations()
    assert queue == [(str(evaluation.pk), 0)]
    assert run(evaluation).status == "DONE"


def test_the_job_runs_every_minute(settings):
    assert {
        "task": "apps.ai_evaluation.tasks.resume_stalled_evaluations",
        "schedule": 60,
    } in settings.CELERY_BEAT_SCHEDULE.values()


def test_constraints():
    for fields in (
        {"done": True, "cost_score": None},
        {"done": True, "suggestions": ""},
        {"done": True, "execution_score": 6},
        {"done": True, "feasibility_score": -1},
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            AIEvaluationFactory(**fields)


def test_agno_writes_no_log(caplog, capfd):
    """Its messages quote the answer of the server, which may quote the idea (FR-104)."""
    run(ask(IdeaFactory(title="[ai:invalid] Título secreto")))
    run(ask(IdeaFactory(title="[ai:fail] Título secreto")))
    out, err = capfd.readouterr()
    for text in (out, err):
        assert "permanent failure" not in text and "secreto" not in text
        assert "validation error" not in text.lower()


# --- The version of the prompt (FR-318, FR-319, FR-327, R307) ------------------------------------


def new_prompt(text):
    return services.create_prompt_version(UserFactory(lab=True), text)


def prompt_sent():
    return last_request()["messages"][0]["content"]


def during_the_call(monkeypatch, action):
    """Runs `action` after the evaluation started and before the AI answers."""
    from apps.ai_evaluation import client

    real = client.evaluate

    def evaluate(payload, prompt_text):
        action()
        return real(payload, prompt_text)

    monkeypatch.setattr(client, "evaluate", evaluate)


def test_the_version_is_chosen_when_the_evaluation_starts():
    evaluation = ask(IdeaFactory())
    assert evaluation.prompt_version is None
    version = new_prompt("Texto novo")
    started, _, prompt_text = services.start(evaluation.pk)
    evaluation.refresh_from_db()
    assert (evaluation.status, evaluation.prompt_version) == ("RUNNING", version)
    assert (started.prompt_version, prompt_text) == (version, "Texto novo")


def test_a_change_applies_to_the_next_evaluation_without_a_restart():
    first = run(ask(IdeaFactory()))
    initial = PromptVersion.objects.get(pk=1)
    assert first.prompt_version == initial and prompt_sent().startswith(initial.text)
    version = new_prompt("Texto novo")
    second = run(ask(IdeaFactory()))
    assert second.prompt_version == version and prompt_sent().startswith("Texto novo\n\n")
    services.reactivate_prompt_version(initial)
    assert run(ask(IdeaFactory())).prompt_version == initial
    first.refresh_from_db()
    second.refresh_from_db()
    assert (first.prompt_version, second.prompt_version) == (initial, version)


def test_a_change_during_the_execution_does_not_affect_it(monkeypatch):
    during_the_call(monkeypatch, lambda: new_prompt("Texto novo"))
    evaluation = run(ask(IdeaFactory()))
    assert (evaluation.status, evaluation.prompt_version_id) == ("DONE", 1)
    assert "Texto novo" not in prompt_sent()


def test_a_new_attempt_uses_the_version_active_at_that_moment():
    evaluation = run(ask(IdeaFactory(title="[ai:unavailable]")))
    version = new_prompt("Texto novo")
    evaluation.refresh_from_db()
    assert (evaluation.status, evaluation.prompt_version_id) == ("PENDING", 1)  # the last attempt
    run(evaluation)
    assert (evaluation.attempts, evaluation.prompt_version) == (2, version)
    assert prompt_sent().startswith("Texto novo\n\n")


def test_a_resumed_evaluation_uses_the_version_active_at_that_moment():
    stuck = AIEvaluationFactory(
        status="RUNNING", started_at=timezone.now() - timedelta(minutes=11), prompt_version_id=1
    )
    version = new_prompt("Texto novo")
    tasks.resume_stalled_evaluations()
    assert run(stuck).status == "DONE"
    assert stuck.prompt_version == version


def test_a_new_request_after_a_failure_uses_the_active_version():
    idea = IdeaFactory(title="[ai:fail]")
    failed = run(ask(idea))
    version = new_prompt("Texto novo")
    assert run(ask(idea)).prompt_version == version
    failed.refresh_from_db()
    assert failed.prompt_version_id == 1


def test_a_version_deleted_during_the_execution(monkeypatch):
    version = new_prompt("Texto novo")

    def delete_it():
        services.reactivate_prompt_version(PromptVersion.objects.get(pk=1))
        services.delete_prompt_version(version)

    during_the_call(monkeypatch, delete_it)
    evaluation = run(ask(IdeaFactory()))
    assert (evaluation.status, evaluation.prompt_version) == ("DONE", None)
    assert evaluation.suggestions and prompt_sent().startswith("Texto novo\n\n")


@pytest.mark.parametrize("marker", ["[ai:fail]", "[ai:invalid]"])
def test_a_bad_prompt_only_affects_the_evaluation(marker):
    version = new_prompt(f"Texto ruim {marker}")
    author = UserFactory()
    client = logged_in(author)
    created = client.post(
        "/api/v1/ideas", {"title": "Filas", "description": "Texto"}, "application/json"
    )
    assert created.status_code == 201
    url = f"/api/v1/ideas/{created.json()['id']}"

    def ask_and_run():
        assert client.post(f"{url}/ai-evaluation").status_code == 202
        run(AIEvaluation.objects.get(status="PENDING"))
        answer = client.get(f"{url}/ai-evaluation").json()
        assert (answer["status"], answer["cost_score"], answer["suggestions"]) == (
            "FAILED",
            None,
            None,
        )

    ask_and_run()
    assert client.patch(url, {"title": "Outro"}, "application/json").status_code == 200
    ask_and_run()
    published = client.post(f"{url}/publish")
    assert (published.status_code, published.json()["status"]) == (200, "IN_REVIEW")
    ask_and_run()
    assert set(AIEvaluation.objects.values_list("prompt_version", flat=True)) == {version.pk}

    services.reactivate_prompt_version(PromptVersion.objects.get(pk=1))
    assert client.post(f"{url}/ai-evaluation").status_code == 202
    assert run(AIEvaluation.objects.get(status="PENDING")).status == "DONE"
