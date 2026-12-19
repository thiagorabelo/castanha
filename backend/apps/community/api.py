from uuid import UUID

from ninja import Router
from ninja.pagination import paginate

from apps.community import services
from apps.community.schemas import VoteIn, VoteOut, VoterOut
from apps.ideas.services import get_visible_idea

router = Router()


@router.put("/ideas/{uuid:idea_id}/vote", response=VoteOut)
def put_vote(request, idea_id: UUID, data: VoteIn):
    idea = get_visible_idea(request.user, idea_id)
    return services.cast_vote(request.user, idea, data.stars)


@router.get("/ideas/{uuid:idea_id}/voters", response=list[VoterOut])
@paginate
def list_voters(request, idea_id: UUID):
    return services.voters(get_visible_idea(request.user, idea_id))
