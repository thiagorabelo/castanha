"""What the Management dashboard reads (FR-081 to FR-084; contracts/api.md, "Painel da Gestão")."""

from datetime import date, datetime, time, timedelta

from django.db.models import Count, OuterRef, Subquery
from django.utils import timezone

from apps.ai_evaluation.models import SCORES, AIEvaluation
from apps.community.models import Comment, Vote
from apps.ideas import queries as catalog_queries
from apps.ideas.models import Idea, IdeaStatus


def ranking():
    """The catalog in rating order (published, not hidden), with the latest finished AI scores.

    Each idea carries `ai_cost_score`, `ai_feasibility_score` and `ai_execution_score`, all None
    when no evaluation is DONE. The suggestions are never read here (FR-025).
    """
    latest_done = AIEvaluation.objects.filter(
        idea=OuterRef("pk"), status=AIEvaluation.Status.DONE
    ).order_by("-completed_at", "-requested_at")
    scores = {f"ai_{name}": Subquery(latest_done.values(name)[:1]) for name in SCORES}
    return catalog_queries.catalog(sort="rating").annotate(**scores)


def status_counts():
    """How many published, not hidden ideas are in each status, zeros included (FR-082)."""
    counts = dict(
        Idea.objects.exclude(status=IdeaStatus.DRAFT)
        .filter(is_hidden=False)
        .values_list("status")
        .annotate(total=Count("pk"))
        .order_by()
    )
    return {status: counts.get(status, 0) for status in IdeaStatus if status != IdeaStatus.DRAFT}


def period(start=None, end=None):
    """The chosen dates; a missing end is the one of the other's year, or of the current year."""
    year = (start or end or timezone.localdate()).year
    if start is None:
        start = date((end.year if end else year), 1, 1)
    if end is None:
        end = date(start.year, 12, 31)
    return start, end


def _bounds(start, end):
    """Both days whole, in the local time zone: [start 00:00, the day after `end` 00:00)."""

    def midnight(day):
        return timezone.make_aware(datetime.combine(day, time.min))

    return midnight(start), midnight(end + timedelta(days=1))


def participation(start, end):
    """What happened between two dates, both included (FR-083).

    Hidden ideas and comments count: they are participation, and only numbers come out. A vote
    counts on the day of its last change (contracts/api.md).
    """
    since, until = _bounds(start, end)
    ideas = Idea.objects.exclude(status=IdeaStatus.DRAFT).filter(
        published_at__gte=since, published_at__lt=until
    )
    votes = Vote.objects.filter(updated_at__gte=since, updated_at__lt=until)
    comments = Comment.objects.filter(created_at__gte=since, created_at__lt=until)
    people = (
        ideas.values_list("author_id")
        .order_by()
        .union(
            votes.values_list("voter_id").order_by(),
            comments.values_list("author_id").order_by(),
        )
    )
    return {
        "ideas_published": ideas.count(),
        "votes": votes.count(),
        "comments": comments.count(),
        "distinct_participants": people.count(),
    }
