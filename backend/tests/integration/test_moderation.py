"""Hiding and restoring ideas and comments (T106; FR-074 to FR-079)."""

import pytest
from django.db import IntegrityError, transaction

from apps.community.services import comment_tree
from apps.curation.models import ModerationAction
from apps.curation.services import hide_comment, hide_idea, restore_comment, restore_idea
from apps.ideas import queries
from apps.ideas.models import IdeaStatus
from config.errors import DomainError
from tests.factories import CommentFactory, IdeaFactory, UserFactory, VoteFactory

pytestmark = pytest.mark.django_db
Action = ModerationAction.Action


@pytest.fixture
def lab():
    return UserFactory(lab=True)


@pytest.fixture
def idea():
    return IdeaFactory(status=IdeaStatus.IN_REVIEW)


def refused(call, *args):
    with pytest.raises(DomainError) as error:
        call(*args)
    return error.value.status, error.value.code


# --- Ideas ---------------------------------------------------------------------------------------


def test_hiding_an_idea_records_it_and_keeps_everything(lab, idea):
    vote = VoteFactory(idea=idea)
    comment = CommentFactory(idea=idea)
    action = hide_idea(lab, idea, "  Dados pessoais de terceiros.  ")

    idea.refresh_from_db()
    assert idea.is_hidden and idea.status == IdeaStatus.IN_REVIEW
    assert ModerationAction.objects.get() == action
    assert (action.target_idea, action.target_comment, action.action) == (idea, None, Action.HIDE)
    assert (action.actor, action.actor_is_author) == (lab, False)
    assert action.justification == "Dados pessoais de terceiros."
    assert idea.votes.get() == vote and idea.comments.get() == comment


def test_a_hidden_idea_leaves_the_catalog_but_not_for_the_lab(lab, idea):
    hide_idea(lab, idea, "Fora do tema.")
    assert idea not in queries.catalog()
    assert idea in queries.catalog(include_hidden=True)


def test_restoring_an_idea_records_it(lab, idea):
    hide_idea(lab, idea, "Fora do tema.")
    action = restore_idea(lab, idea, "Revisto.")
    idea.refresh_from_db()
    assert not idea.is_hidden
    assert (action.action, action.justification, action.target_idea) == (
        Action.RESTORE,
        "Revisto.",
        idea,
    )
    assert idea in queries.catalog()


def test_the_restore_justification_is_optional(lab, idea):
    hide_idea(lab, idea, "Fora do tema.")
    assert restore_idea(lab, idea).justification is None


@pytest.mark.parametrize("justification", ["", "   ", None])
def test_hiding_needs_a_justification(lab, idea, justification):
    assert refused(hide_idea, lab, idea, justification) == (422, "validation_error")
    comment = CommentFactory(idea=idea)
    assert refused(hide_comment, lab, comment, justification) == (422, "validation_error")
    idea.refresh_from_db()
    comment.refresh_from_db()
    assert not idea.is_hidden and not comment.is_hidden
    assert not ModerationAction.objects.exists()


def test_a_draft_cannot_be_hidden():
    draft = IdeaFactory(author__is_lab=True)
    assert refused(hide_idea, draft.author, draft, "Teste") == (409, "not_published")


def test_hiding_twice_and_restoring_what_is_shown_are_refused(lab, idea):
    assert refused(restore_idea, lab, idea) == (409, "not_hidden")
    hide_idea(lab, idea, "Fora do tema.")
    assert refused(hide_idea, lab, idea, "De novo") == (409, "already_hidden")
    assert ModerationAction.objects.count() == 1


@pytest.mark.parametrize("who", ["server", "management", "author"])
def test_only_the_lab_moderates(idea, who):
    actor = {
        "server": UserFactory(),
        "management": UserFactory(management=True),
        "author": idea.author,
    }[who]
    comment = CommentFactory(idea=idea)
    assert refused(hide_idea, actor, idea, "Teste") == (403, "forbidden")
    assert refused(hide_comment, actor, comment, "Teste") == (403, "forbidden")
    assert refused(restore_idea, actor, idea) == (403, "forbidden")
    assert refused(restore_comment, actor, comment) == (403, "forbidden")


def test_the_lab_may_hide_its_own_idea_and_it_is_recorded():
    idea = IdeaFactory(status=IdeaStatus.REVIEW_CLOSED, author__is_lab=True)
    assert hide_idea(idea.author, idea, "Publiquei por engano.").actor_is_author is True
    assert restore_idea(idea.author, idea).actor_is_author is True


# --- Comments ------------------------------------------------------------------------------------


def test_hiding_a_comment_keeps_its_replies(lab, idea):
    reader = UserFactory()
    comment = CommentFactory(idea=idea, text="Texto ofensivo")
    reply = CommentFactory(idea=idea, parent=comment, text="Resposta")
    action = hide_comment(lab, comment, "Ofensivo.")

    comment.refresh_from_db()
    assert comment.is_hidden
    assert (action.target_idea, action.target_comment, action.action) == (
        None,
        comment,
        Action.HIDE,
    )
    [node] = comment_tree(reader, idea)
    assert (node.hidden, node.text, node.author) == (True, None, None)
    assert [child.id for child in node.replies] == [reply.pk]
    [seen_by_lab] = comment_tree(lab, idea)
    assert (seen_by_lab.hidden, seen_by_lab.text) == (True, "Texto ofensivo")


def test_restoring_a_comment_shows_it_again(lab, idea):
    comment = CommentFactory(idea=idea, text="Texto")
    hide_comment(lab, comment, "Ofensivo.")
    action = restore_comment(lab, comment)
    comment.refresh_from_db()
    assert not comment.is_hidden and action.action == Action.RESTORE
    assert comment_tree(UserFactory(), idea)[0].text == "Texto"


def test_comment_states_are_checked(lab, idea):
    comment = CommentFactory(idea=idea)
    assert refused(restore_comment, lab, comment) == (409, "not_hidden")
    hide_comment(lab, comment, "Ofensivo.")
    assert refused(hide_comment, lab, comment, "De novo") == (409, "already_hidden")


def test_comments_of_a_hidden_idea_can_be_moderated(lab, idea):
    comment = CommentFactory(idea=idea)
    hide_idea(lab, idea, "Dados pessoais.")
    assert hide_comment(lab, comment, "Também.").target_comment == comment


@pytest.mark.parametrize(
    ("actor", "expected"),
    [("unrelated", False), ("comment_author", True), ("idea_author", True)],
)
def test_actor_is_author_covers_the_content_and_the_idea(actor, expected):
    """FR-079: the author of the comment or of the idea."""
    idea = IdeaFactory(status=IdeaStatus.IN_REVIEW, author__is_lab=True)
    writer = UserFactory(lab=True)
    comment = CommentFactory(idea=idea, author=writer)
    moderator = {
        "unrelated": UserFactory(lab=True),
        "comment_author": writer,
        "idea_author": idea.author,
    }[actor]
    assert hide_comment(moderator, comment, "Teste").actor_is_author is expected


# --- The record is permanent (data-model.md) ----------------------------------------------------


def test_the_record_cannot_change_except_the_justification(lab, idea):
    action = hide_idea(lab, idea, "Texto com um nome")
    action.justification = "Texto corrigido"
    action.save()
    ModerationAction.objects.filter(pk=action.pk).update(justification="Outro texto")
    action.refresh_from_db()
    action.action = Action.RESTORE
    with pytest.raises(ValueError, match="permanent"):
        action.save()
    with pytest.raises(ValueError, match="permanent"):
        ModerationAction.objects.update(actor=UserFactory())
    with pytest.raises(ValueError, match="permanent"):
        action.delete()
    with pytest.raises(ValueError, match="permanent"):
        ModerationAction.objects.all().delete()


def test_the_database_checks_target_and_justification(lab, idea):
    comment = CommentFactory(idea=idea)
    invalid = [
        {
            "target_idea": idea,
            "target_comment": comment,
            "action": Action.HIDE,
            "justification": "x",
        },
        {"action": Action.HIDE, "justification": "x"},
        {"target_idea": idea, "action": Action.HIDE, "justification": None},
        {"target_idea": idea, "action": Action.HIDE, "justification": "  "},
    ]
    for fields in invalid:
        with pytest.raises(IntegrityError), transaction.atomic():
            ModerationAction.objects.create(actor=lab, actor_is_author=False, **fields)
    ModerationAction.objects.create(
        actor=lab, actor_is_author=False, target_idea=idea, action=Action.RESTORE
    )
