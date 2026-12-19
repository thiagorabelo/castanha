from enum import StrEnum
from uuid import UUID

from ninja import Field, Query, Router, Schema, Status
from ninja.pagination import paginate
from pydantic import field_validator

from apps.ideas import queries, services
from apps.ideas.models import IdeaStatus
from apps.ideas.search import MAX_QUERY_LENGTH
from config.errors import DomainError
from apps.ideas.schemas import (
    IdeaDetailOut,
    IdeaIn,
    IdeaPatchIn,
    IdeaSummaryOut,
    IdeaUpdatedOut,
)

router = Router()


class CatalogSort(StrEnum):
    RATING = "rating"
    PUBLISHED = "published"


class CatalogFilters(Schema):
    q: str = Field("", max_length=MAX_QUERY_LENGTH)
    status: IdeaStatus | None = None
    sort: CatalogSort = CatalogSort.PUBLISHED
    include_hidden: bool = False

    @field_validator("status")
    @classmethod
    def not_a_draft(cls, value):
        if value == IdeaStatus.DRAFT:
            raise ValueError("a draft is not in the catalog")
        return value


@router.get("/ideas", response=list[IdeaSummaryOut])
@paginate
def list_ideas(request, filters: Query[CatalogFilters]):
    """Search, filter and order (FR-050 to FR-053). Hidden ideas are for the Laboratório only."""
    if filters.include_hidden and not request.user.is_lab:
        raise DomainError(403, "forbidden", "Só o Laboratório vê as ideias ocultadas.")
    return queries.catalog(
        q=filters.q,
        status=filters.status,
        sort=filters.sort,
        include_hidden=filters.include_hidden,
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
