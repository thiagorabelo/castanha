"""Who sees what about an idea: the only place with this rule (Principle III, research R7).

Every output schema and every e-mail must go through these functions. Access to the emergency
panel is deliberately not considered here: it does not change what the API shows.
"""

from apps.ideas.models import IdeaStatus


def _is_author(user, idea):
    return idea.author_id == user.pk


def can_view_idea(user, idea):
    """Drafts belong to the author; hidden ideas, to the author and the Laboratório."""
    if _is_author(user, idea):
        return True
    if idea.status == IdeaStatus.DRAFT:
        return False
    return user.is_lab or not idea.is_hidden


def can_see_author(user, idea):
    """Matrix in contracts/api.md. Once revealed, the author stays visible (FR-061)."""
    return _is_author(user, idea) or user.is_lab or idea.author_revealed


def _author_or_lab(user, idea):
    return _is_author(user, idea) or (user.is_lab and can_view_idea(user, idea))


def can_see_original_filename(user, idea):
    """The original name may identify the author, so revealing the author does not release it."""
    return _author_or_lab(user, idea)


def can_see_ai_evaluation(user, idea):
    """Scores and suggestions; Management gets only the scores, through the dashboard (FR-025)."""
    return _author_or_lab(user, idea)
