"""The dashboard queries (T126; FR-081 to FR-084, contracts/api.md "Painel da Gestão")."""

from datetime import date, datetime, timedelta

import pytest
from django.utils import timezone

from apps.ai_evaluation.models import AIEvaluation
from apps.community.models import Comment, Vote
from apps.dashboard import queries
from apps.ideas import queries as catalog_queries
from apps.ideas.models import IdeaStatus
from tests.factories import (
    AIEvaluationFactory,
    CommentFactory,
    IdeaFactory,
    UserFactory,
    VoteFactory,
)

pytestmark = pytest.mark.django_db
S = IdeaStatus
YEAR = timezone.localdate().year


def at(day, hour=12):
    """An aware moment in the local time zone."""
    return timezone.make_aware(datetime.combine(day, datetime.min.time()).replace(hour=hour))


def published(status=S.IN_REVIEW, **fields):
    return IdeaFactory(status=status, **fields)


# --- Ranking (FR-081, FR-084) -------------------------------------------------------------------


def test_the_ranking_has_the_order_of_the_catalog():
    ideas = [
        published(vote_count=2, vote_sum=6),
        published(vote_count=2, vote_sum=9),
        published(vote_count=10, vote_sum=45),
        published(),
        published(status=S.ARCHIVED, vote_count=1, vote_sum=5),
    ]
    expected = list(catalog_queries.catalog(sort="rating"))
    assert [idea.pk for idea in queries.ranking()] == [idea.pk for idea in expected]
    assert len(expected) == len(ideas)


def test_the_ranking_leaves_out_drafts_and_hidden_ideas():
    shown = published()
    IdeaFactory()
    published(is_hidden=True, vote_count=1, vote_sum=5)
    assert [idea.pk for idea in queries.ranking()] == [shown.pk]


def test_the_ranking_has_the_latest_done_ai_scores():
    idea = published()
    AIEvaluationFactory(
        idea=idea,
        done=True,
        cost_score=1,
        feasibility_score=1,
        execution_score=1,
        completed_at=timezone.now() - timedelta(days=2),
    )
    AIEvaluationFactory(
        idea=idea,
        done=True,
        cost_score=5,
        feasibility_score=4,
        execution_score=2,
        completed_at=timezone.now() - timedelta(days=1),
    )
    AIEvaluationFactory(idea=idea, status=AIEvaluation.Status.FAILED)
    AIEvaluationFactory(idea=idea)  # pending, the most recent request
    [row] = queries.ranking()
    assert (row.ai_cost_score, row.ai_feasibility_score, row.ai_execution_score) == (5, 4, 2)


@pytest.mark.parametrize("state", [None, AIEvaluation.Status.FAILED, AIEvaluation.Status.PENDING])
def test_an_idea_without_a_done_evaluation_has_no_ai_scores(state):
    idea = published()
    if state:
        AIEvaluationFactory(idea=idea, status=state)
    [row] = queries.ranking()
    assert (row.ai_cost_score, row.ai_feasibility_score, row.ai_execution_score) == (
        None,
        None,
        None,
    )


def test_a_zero_score_is_still_a_score():
    AIEvaluationFactory(idea=published(), done=True, execution_score=0)
    [row] = queries.ranking()
    assert row.ai_execution_score == 0


# --- Status counts (FR-082) ---------------------------------------------------------------------


def test_status_counts_cover_every_published_status():
    published()
    published()
    published(status=S.PRIORITIZED)
    published(status=S.ARCHIVED, is_hidden=True)
    IdeaFactory()
    counts = queries.status_counts()
    assert set(counts) == {status for status in S if status != S.DRAFT}
    assert counts[S.IN_REVIEW] == 2 and counts[S.PRIORITIZED] == 1
    assert counts[S.ARCHIVED] == 0 and counts[S.IMPLEMENTED] == 0


# --- Participation (FR-083) ---------------------------------------------------------------------


def test_the_default_period_is_the_current_year():
    assert queries.period() == (date(YEAR, 1, 1), date(YEAR, 12, 31))


def test_a_missing_end_comes_from_the_year_of_the_other():
    assert queries.period(start=date(2001, 6, 1)) == (date(2001, 6, 1), date(2001, 12, 31))
    assert queries.period(end=date(2001, 6, 30)) == (date(2001, 1, 1), date(2001, 6, 30))


def test_participation_counts_what_happened_in_the_period():
    inside, before, after = date(YEAR, 3, 10), date(YEAR, 2, 28), date(YEAR, 4, 1)
    idea = published(published_at=at(inside))
    published(published_at=at(before))
    IdeaFactory()  # drafts are not published
    VoteFactory(idea=idea)
    VoteFactory(idea=idea)
    CommentFactory(idea=idea)
    Vote.objects.update(updated_at=at(inside))
    Comment.objects.update(created_at=at(inside))
    old_vote = VoteFactory(idea=idea)
    Vote.objects.filter(pk=old_vote.pk).update(updated_at=at(after))

    result = queries.participation(date(YEAR, 3, 1), date(YEAR, 3, 31))
    assert result == {"ideas_published": 1, "votes": 2, "comments": 1, "distinct_participants": 4}


def test_a_vote_counts_by_its_last_change():
    idea = published(published_at=at(date(YEAR, 1, 5)))
    vote = VoteFactory(idea=idea)
    Vote.objects.filter(pk=vote.pk).update(updated_at=at(date(YEAR, 6, 2)))
    assert queries.participation(date(YEAR, 1, 1), date(YEAR, 1, 31))["votes"] == 0
    assert queries.participation(date(YEAR, 6, 1), date(YEAR, 6, 30))["votes"] == 1


def test_the_period_includes_both_ends_in_local_time():
    first, last = date(YEAR, 5, 1), date(YEAR, 5, 31)
    published(published_at=at(first, hour=0))
    published(published_at=at(last, hour=23))
    published(published_at=at(last + timedelta(days=1), hour=0))
    assert queries.participation(first, last)["ideas_published"] == 2


def test_each_participant_counts_once():
    person = UserFactory()
    day = date(YEAR, 7, 7)
    own = published(author=person, published_at=at(day))
    other = published(published_at=at(day))
    VoteFactory(idea=other, voter=person)
    CommentFactory(idea=own, author=person)
    CommentFactory(idea=other, author=person)
    Vote.objects.update(updated_at=at(day))
    Comment.objects.update(created_at=at(day))
    result = queries.participation(day, day)
    assert result["distinct_participants"] == 2  # the person and the author of `other`
    assert (result["votes"], result["comments"]) == (1, 2)


def test_an_empty_period_has_zeros():
    assert queries.participation(date(YEAR - 5, 1, 1), date(YEAR - 5, 1, 2)) == {
        "ideas_published": 0,
        "votes": 0,
        "comments": 0,
        "distinct_participants": 0,
    }
