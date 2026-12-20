"""The Management dashboard (FR-080 to FR-085; contracts/api.md, "Painel da Gestão")."""

from ninja import Query, Router
from ninja.pagination import paginate

from apps.dashboard import queries
from apps.dashboard.schemas import ParticipationOut, PeriodIn, RankingItemOut
from config.errors import DomainError

router = Router()


def _require_dashboard(user):
    """Management or the Laboratório, read again on every request: a revocation counts at once."""
    if not (user.is_management or user.is_lab):
        raise DomainError(403, "forbidden", "O painel é só para a Gestão e o Laboratório.")


@router.get("/dashboard/ranking", response=list[RankingItemOut])
@paginate
def get_ranking(request):
    _require_dashboard(request.user)
    return queries.ranking()


@router.get("/dashboard/status-counts", response=dict[str, int])
def get_status_counts(request):
    _require_dashboard(request.user)
    return queries.status_counts()


@router.get("/dashboard/participation", response=ParticipationOut)
def get_participation(request, chosen: Query[PeriodIn]):
    """Default: the current year (FR-083)."""
    _require_dashboard(request.user)
    return queries.participation(*queries.period(chosen.start, chosen.end))
