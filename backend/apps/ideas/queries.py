"""Reading the catalog: the filters and the order that the dashboard reuses (research R1, R8)."""

from django.db.models import DecimalField, F, Value
from django.db.models.functions import Cast, NullIf

from apps.ideas.models import Idea, IdeaStatus
from apps.ideas.search import search_filter


def order_by_rating(queryset):
    """Highest average first, then more votes, then newest; ideas without votes come last.

    The average is `vote_sum / vote_count`, not rounded, and matches the expression index
    `idea_rating` (research R8).
    """
    average = Cast("vote_sum", DecimalField()) / NullIf(F("vote_count"), Value(0))
    return queryset.order_by(
        average.desc(nulls_last=True), F("vote_count").desc(), F("published_at").desc(), "pk"
    )


def catalog(*, q="", status=None, sort="published", include_hidden=False):
    """The published ideas (never drafts), filtered and ordered as the person asked."""
    ideas = Idea.objects.exclude(status=IdeaStatus.DRAFT)
    if not include_hidden:
        ideas = ideas.filter(is_hidden=False)
    if status:
        ideas = ideas.filter(status=status)
    if (text_filter := search_filter(q)) is not None:
        ideas = ideas.filter(text_filter)
    ideas = ideas.select_related("author").defer("description", "search_vector")
    if sort == "rating":
        return order_by_rating(ideas)
    return ideas.order_by("-published_at", "pk")
