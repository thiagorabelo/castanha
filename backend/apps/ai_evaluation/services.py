"""Requests to the AI and their states, and the versions of the prompt (data-model.md).

Lock order: always the idea before its evaluation.
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.http import Http404
from django.utils import timezone

from apps.ai_evaluation.models import AIEvaluation, PromptVersion
from apps.ai_evaluation.payload import build_ai_payload
from apps.ideas.models import Idea
from apps.ideas.policies import can_see_ai_evaluation
from apps.notifications.models import Notification
from apps.notifications.services import notify
from config.errors import DomainError

logger = logging.getLogger(__name__)
Status = AIEvaluation.Status
BACKOFF_BASE_SECONDS = 15
PROMPT_MAX_CHARS = 10_000


def latest_evaluation(idea):
    """The one shown to the author, in any state, including FAILED."""
    evaluation = idea.ai_evaluations.order_by("-requested_at").first()
    if evaluation:
        evaluation.idea = idea
    return evaluation


def request_evaluation(user, idea):
    """The only trigger that sends content to the AI (FR-015). Returns (evaluation, created)."""
    if not can_see_ai_evaluation(user, idea):
        raise Http404
    if idea.author_id != user.pk:
        raise DomainError(403, "forbidden", "Só o autor pode pedir a avaliação da IA.")
    with transaction.atomic():
        idea = Idea.objects.select_for_update().filter(pk=idea.pk).first()
        if idea is None:
            raise Http404
        latest = latest_evaluation(idea)
        if latest and latest.status in (Status.PENDING, Status.RUNNING):
            return latest, False
        if not idea.editable and not (latest and latest.status == Status.FAILED):
            raise DomainError(
                409,
                "evaluation_not_allowed",
                "Depois de publicada, a ideia só pode ser enviada de novo à IA se a última "
                "avaliação tiver falhado.",
            )
        evaluation = AIEvaluation.objects.create(idea=idea, evaluated_version=idea.content_version)
        transaction.on_commit(lambda: enqueue(evaluation.pk))
    return evaluation, True


def cancel_pending_evaluation(idea):
    """Called by every edit, with the idea locked. Returns whether a request was cancelled."""
    deleted, _ = AIEvaluation.objects.filter(idea=idea, status=Status.PENDING).delete()
    return deleted > 0


def enqueue(evaluation_id, countdown=0):
    from apps.ai_evaluation.tasks import evaluate_idea

    try:
        evaluate_idea.apply_async((str(evaluation_id),), countdown=countdown, retry=False)
    except Exception as exc:  # broker down: the periodic job picks it up
        logger.warning("evaluation %s not queued: %s", evaluation_id, exc)


# --- One run, called by the task ----------------------------------------------------------------


def _lock(evaluation_id, **state):
    """The evaluation with its idea locked, or None if it is gone or in another state."""
    idea = (
        Idea.objects.select_for_update(of=("self",))
        .select_related("author")
        .filter(ai_evaluations=evaluation_id)
        .first()
    )
    evaluation = AIEvaluation.objects.select_for_update().filter(pk=evaluation_id, **state).first()
    if idea is None or evaluation is None:
        return None
    evaluation.idea = idea
    return evaluation


@transaction.atomic
def start(evaluation_id):
    """PENDING → RUNNING. Returns (evaluation, payload, prompt text), or None if nothing to do.

    The content is read under the lock, so what is sent is exactly the version requested. The
    version of the prompt is the active one now, and it stays until the end of this run (R307).
    """
    if not settings.AI_ENABLED:
        return None
    evaluation = _lock(evaluation_id, status=Status.PENDING)
    if evaluation is None or evaluation.attempts >= settings.AI_MAX_ATTEMPTS:
        return None
    if evaluation.evaluated_version != evaluation.idea.content_version:
        evaluation.delete()
        return None
    payload = build_ai_payload(evaluation.idea)
    prompt = PromptVersion.objects.get(is_active=True)
    evaluation.status = Status.RUNNING
    evaluation.started_at = timezone.now()
    evaluation.attempts += 1
    evaluation.model_name = settings.AI_MODEL
    evaluation.prompt_version = prompt
    evaluation.skipped_attachments = payload.skipped
    evaluation.save()
    return evaluation, payload, prompt.text


def _running(evaluation):
    """The row of this very run; None if it was resumed by another one or deleted."""
    return _lock(evaluation.pk, status=Status.RUNNING, started_at=evaluation.started_at)


@transaction.atomic
def complete(run, result):
    evaluation = _running(run)
    if evaluation is None:
        return
    evaluation.status = Status.DONE
    evaluation.cost_score = result.cost_score
    evaluation.feasibility_score = result.feasibility_score
    evaluation.execution_score = result.execution_score
    evaluation.suggestions = result.suggestions
    evaluation.completed_at = timezone.now()
    evaluation.save()
    notify(
        recipient=evaluation.idea.author,
        reason=Notification.Reason.AI_EVALUATION_READY,
        idea=evaluation.idea,
    )


def _mark_failed(evaluation, reason):
    evaluation.status = Status.FAILED
    evaluation.failure_reason = reason
    evaluation.completed_at = timezone.now()
    evaluation.save()


@transaction.atomic
def fail(run, reason):
    evaluation = _running(run)
    if evaluation is not None:
        _mark_failed(evaluation, reason)


@transaction.atomic
def postpone(run, *, is_timeout):
    """The AI is down or slow: back to PENDING, with a new attempt or waiting for a new cycle."""
    evaluation = _running(run)
    if evaluation is None:
        return
    evaluation.status = Status.PENDING
    evaluation.started_at = None
    if evaluation.attempts < settings.AI_MAX_ATTEMPTS:
        delay = min(
            BACKOFF_BASE_SECONDS * 2**evaluation.attempts, settings.AI_RETRY_BACKOFF_MAX_SECONDS
        )
        evaluation.queued_at = timezone.now()
        transaction.on_commit(lambda: enqueue(evaluation.pk, delay))
    elif not is_timeout:
        evaluation.timeout_cycles = 0
    elif _ai_answers_other_ideas(evaluation):
        evaluation.timeout_cycles += 1
        if evaluation.timeout_cycles >= settings.AI_MAX_TIMEOUT_CYCLES:
            _mark_failed(evaluation, "timeout")
            return
    evaluation.save()


def _stale_limit():
    return timezone.now() - timedelta(minutes=settings.AI_STALE_MINUTES)


def _ai_answers_other_ideas(evaluation):
    """Otherwise the timeout cannot be told from the AI being down (FR-027)."""
    return (
        AIEvaluation.objects.filter(status=Status.DONE, completed_at__gte=_stale_limit())
        .exclude(idea=evaluation.idea)
        .exists()
    )


def resume_stalled():
    """Starts a new cycle for what is waiting for too long or was interrupted."""
    if not settings.AI_ENABLED:
        return
    limit = _stale_limit()
    for state in (
        {"status": Status.PENDING, "queued_at__lt": limit},
        {"status": Status.RUNNING, "started_at__lt": limit},
    ):
        stalled = AIEvaluation.objects.filter(**state)
        for evaluation_id in list(stalled.values_list("pk", flat=True)):
            resumed = stalled.filter(pk=evaluation_id).update(
                status=Status.PENDING, started_at=None, attempts=0, queued_at=timezone.now()
            )
            if resumed:
                enqueue(evaluation_id)


# --- Versions of the prompt (R304) ---------------------------------------------------------------


def clean_prompt_text(text):
    """The text as it is stored, or a DomainError. Also used by the form of the admin."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()  # browsers send CRLF
    if not text:
        raise DomainError(422, "prompt_empty", "Escreva o texto do prompt.")
    if len(text) > PROMPT_MAX_CHARS:
        size, limit = (f"{number:,}".replace(",", ".") for number in (len(text), PROMPT_MAX_CHARS))
        raise DomainError(
            422, "prompt_too_long", f"O texto tem {size} caracteres. O limite é {limit}."
        )
    return text


def lock_prompt_versions():
    """Every change waits here for the previous one, until the end of the transaction.

    The lock is on version 1, which always exists. Whoever waited for the active version itself
    would get nothing, because it is no longer the active one. `no_key` lets the evaluations that
    are starting refer to version 1 meanwhile.
    """
    PromptVersion.objects.select_for_update(no_key=True).get(pk=PromptVersion.FIRST)


def _activate(version):
    PromptVersion.objects.filter(is_active=True).update(is_active=False)
    version.is_active = True
    version.save()


@transaction.atomic
def create_prompt_version(author, text):
    """The new version replaces the active one."""
    if author is None:
        raise ValueError("author is required: only version 1 has none")
    text = clean_prompt_text(text)
    lock_prompt_versions()
    version = PromptVersion(author=author, text=text)
    _activate(version)
    return version


@transaction.atomic
def reactivate_prompt_version(version):
    """Returns whether anything changed."""
    lock_prompt_versions()
    version = _stored(version)
    if version.is_active:
        return False
    _activate(version)
    return True


@transaction.atomic
def delete_prompt_version(version):
    """The evaluations that used it stay, without the version (FR-328)."""
    lock_prompt_versions()
    version = _stored(version)
    if not version.is_deletable:
        raise DomainError(
            409,
            "prompt_version_not_deletable",
            "A versão ativa e a nº 1 não podem ser excluídas.",
        )
    version.delete()


def _stored(version):
    """Read again under the lock: the page may have been opened before another change."""
    stored = PromptVersion.objects.filter(pk=version.pk).first()
    if stored is None:
        raise Http404
    return stored
