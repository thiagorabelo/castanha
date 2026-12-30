from celery import shared_task

from apps.ai_evaluation import services


@shared_task
def evaluate_idea(evaluation_id):
    """One attempt. A repeated entry in the queue finds another state and does nothing."""
    from apps.ai_evaluation import client  # Agno takes seconds to load, and only this needs it

    started = services.start(evaluation_id)
    if started is None:
        return
    run, payload, prompt_text = started
    try:
        result = client.evaluate(payload, prompt_text)
    except client.TransientError as exc:
        services.postpone(run, is_timeout=exc.is_timeout)
    except client.PermanentError as exc:
        services.fail(run, exc.reason)
    else:
        services.complete(run, result)


@shared_task
def resume_stalled_evaluations():
    """Every minute."""
    services.resume_stalled()
