from uuid import UUID

from ninja import Router, Status
from ninja.pagination import paginate

from apps.ideas import services
from apps.ideas.models import Idea, IdeaStatus
from apps.ideas.schemas import (
    IdeaDetailOut,
    IdeaIn,
    IdeaPatchIn,
    IdeaSummaryOut,
    IdeaUpdatedOut,
)

router = Router()


@router.get("/ideas", response=list[IdeaSummaryOut])
@paginate
def list_ideas(request):
    """Newest first. Search, filter and the order by rating arrive with US4."""
    return (
        Idea.objects.exclude(status=IdeaStatus.DRAFT)
        .filter(is_hidden=False)
        .select_related("author")
        .defer("description", "search_vector")
        .order_by("-published_at", "pk")
    )


@router.post("/ideas", response={201: IdeaDetailOut})
def create_idea(request, data: IdeaIn):
    return Status(201, services.create_idea(request.user, **data.dict()))


@router.get("/ideas/mine", response=list[IdeaSummaryOut])
@paginate
def list_my_ideas(request):
    return (
        request.user.ideas.select_related("author")
        .defer("description", "search_vector")
        .order_by("-created_at", "pk")
    )


@router.get("/ideas/{uuid:idea_id}", response=IdeaDetailOut)
def get_idea(request, idea_id: UUID):
    return services.get_visible_idea(request.user, idea_id)


@router.patch("/ideas/{uuid:idea_id}", response=IdeaUpdatedOut)
def update_idea(request, idea_id: UUID, data: IdeaPatchIn):
    idea = services.get_visible_idea(request.user, idea_id)
    fields = data.dict(exclude_none=True)
    idea.evaluation_cancelled = services.update_idea(request.user, idea, **fields)
    return idea


@router.delete("/ideas/{uuid:idea_id}", response={204: None})
def delete_idea(request, idea_id: UUID):
    services.delete_idea(request.user, services.get_visible_idea(request.user, idea_id))
    return Status(204, None)


@router.post("/ideas/{uuid:idea_id}/publish", response=IdeaDetailOut)
def publish_idea(request, idea_id: UUID):
    idea = services.get_visible_idea(request.user, idea_id)
    services.publish_idea(request.user, idea)
    return idea
