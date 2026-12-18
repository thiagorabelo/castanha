from uuid import UUID

from django.http import Http404
from ninja import Router, Status

from apps.ai_evaluation import services
from apps.ai_evaluation.schemas import AIEvaluationOut
from apps.ideas.policies import can_see_ai_evaluation
from apps.ideas.services import get_visible_idea

router = Router()


@router.get("/ideas/{uuid:idea_id}/ai-evaluation", response={200: AIEvaluationOut, 204: None})
def get_ai_evaluation(request, idea_id: UUID):
    idea = get_visible_idea(request.user, idea_id)
    if not can_see_ai_evaluation(request.user, idea):
        raise Http404
    evaluation = services.latest_evaluation(idea)
    return evaluation if evaluation else Status(204, None)


@router.post(
    "/ideas/{uuid:idea_id}/ai-evaluation", response={200: AIEvaluationOut, 202: AIEvaluationOut}
)
def request_ai_evaluation(request, idea_id: UUID):
    idea = get_visible_idea(request.user, idea_id)
    evaluation, created = services.request_evaluation(request.user, idea)
    return Status(202 if created else 200, evaluation)
