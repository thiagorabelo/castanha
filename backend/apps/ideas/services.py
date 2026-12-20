"""What the author does with a draft (FR-011, FR-019 to FR-024)."""

from contextlib import contextmanager

from django.db import transaction
from django.http import Http404

from apps.ai_evaluation.services import cancel_pending_evaluation
from apps.ideas.lifecycle import transition
from apps.ideas.models import ActorRole, Idea, IdeaStatus
from apps.ideas.policies import can_view_idea
from config.errors import DomainError


def get_visible_idea(user, idea_id):
    """An idea the person may not see is answered as one that does not exist."""
    idea = Idea.objects.select_related("author").filter(pk=idea_id).first()
    if idea is None or not can_view_idea(user, idea):
        raise Http404
    return idea


class _Edit:
    def __init__(self, idea):
        self.idea = idea
        self.evaluation_cancelled = False

    def content_changed(self):
        """The request to the AI was about the previous content, so it ends here (FR-015)."""
        self.idea.content_version += 1
        self.idea.save()
        self.evaluation_cancelled = cancel_pending_evaluation(self.idea)


@contextmanager
def edit_draft(user, idea):
    """Transaction with the idea locked, only for the author and while it is a draft."""
    with transaction.atomic():
        locked = Idea.objects.select_for_update().filter(pk=idea.pk).first()
        if locked is None:
            raise Http404
        if locked.author_id != user.pk:
            raise DomainError(403, "forbidden", "Só o autor pode alterar a ideia.")
        if not locked.editable:
            raise DomainError(
                409, "not_editable", "A ideia já foi publicada e não pode mais ser alterada."
            )
        yield _Edit(locked)


def create_idea(user, *, title, description):
    return Idea.objects.create(author=user, title=title, description=description)


def update_idea(user, idea, **fields):
    """Returns whether a waiting evaluation was cancelled. Saving the same text is not an edit."""
    with edit_draft(user, idea) as edit:
        changed = {
            name: value for name, value in fields.items() if getattr(edit.idea, name) != value
        }
        if changed:
            for name, value in changed.items():
                setattr(edit.idea, name, value)
            edit.content_changed()
    idea.refresh_from_db()
    return edit.evaluation_cancelled


def delete_idea(user, idea):
    """Takes the attachments, with their files, the evaluations and the e-mails along."""
    with edit_draft(user, idea) as edit:
        edit.idea.delete()


def publish_idea(user, idea):
    transition(idea, IdeaStatus.IN_REVIEW, user, ActorRole.AUTHOR)
