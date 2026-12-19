from uuid import UUID

from ninja import Router, Status
from ninja.pagination import paginate

from apps.community import services
from apps.community.schemas import CommentIn, CommentOut, VoteIn, VoteOut, VoterOut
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


@router.get("/ideas/{uuid:idea_id}/comments", response=list[CommentOut])
def list_comments(request, idea_id: UUID):
    return services.comment_tree(request.user, get_visible_idea(request.user, idea_id))


@router.post("/ideas/{uuid:idea_id}/comments", response={201: CommentOut})
def post_comment(request, idea_id: UUID, data: CommentIn):
    idea = get_visible_idea(request.user, idea_id)
    comment = services.create_comment(request.user, idea, data.text, data.parent_id)
    return Status(201, services.comment_node(request.user, comment))
