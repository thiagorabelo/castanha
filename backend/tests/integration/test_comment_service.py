"""The comment service: who may comment, replies, and the e-mails (T084; FR-040 to FR-045)."""

import pytest

from apps.community.models import Comment
from apps.community.services import comment_tree, create_comment
from apps.ideas.models import IdeaStatus
from apps.notifications.models import Notification
from config.errors import DomainError
from tests.factories import CommentFactory, IdeaFactory, UserFactory

pytestmark = pytest.mark.django_db

S = IdeaStatus
OPEN = [S.IN_REVIEW, S.REVIEW_CLOSED, S.SENT_TO_MANAGEMENT, S.PRIORITIZED]
CLOSED = [S.IN_EXECUTION, S.IMPLEMENTED, S.ARCHIVED]


@pytest.fixture
def idea():
    return IdeaFactory(status=S.IN_REVIEW)


def emails():
    """`(reason, recipient)` of every e-mail written so far."""
    return sorted(Notification.objects.values_list("reason", "recipient__pk"), key=str)


def codes(error):
    return error.value.status, error.value.code


# --- Who may comment (FR-040, FR-045) ----------------------------------------------------------


@pytest.mark.parametrize("status", OPEN)
def test_the_discussion_is_open_in_four_statuses(status):
    idea = IdeaFactory(status=status)
    comment = create_comment(UserFactory(), idea, "Boa ideia.")
    assert comment.pk and comment.idea == idea and comment.parent is None


@pytest.mark.parametrize("status", [*CLOSED, S.DRAFT])
def test_a_closed_discussion_takes_no_comment_or_reply(status):
    idea = IdeaFactory(status=status)
    parent = CommentFactory(idea=idea)
    for parent_id in (None, parent.pk):
        with pytest.raises(DomainError) as error:
            create_comment(idea.author, idea, "Tarde demais.", parent_id)
        assert codes(error) == (409, "discussion_closed")
    assert Comment.objects.count() == 1


def test_a_hidden_idea_takes_comments_only_from_the_lab():
    idea = IdeaFactory(status=S.IN_REVIEW, is_hidden=True)
    for user in (UserFactory(), idea.author):
        with pytest.raises(DomainError) as error:
            create_comment(user, idea, "Posso?")
        assert codes(error) == (409, "discussion_closed")
    assert create_comment(UserFactory(lab=True), idea, "Moderação.").pk


def test_everybody_may_comment_whatever_their_role():
    idea = IdeaFactory(status=S.IN_REVIEW)
    for user in (UserFactory(lab=True), UserFactory(management=True), idea.author, UserFactory()):
        assert create_comment(user, idea, "Opinião.").author == user


def test_text_is_kept_as_written_without_the_edges():
    comment = create_comment(UserFactory(), IdeaFactory(status=S.IN_REVIEW), "  Olá\n\nmundo  ")
    assert comment.text == "Olá\n\nmundo"


@pytest.mark.parametrize("text", ["", "   ", "\n\t", "a\x00b", "x" * 5001])
def test_invalid_text_is_refused(text):
    idea = IdeaFactory(status=S.IN_REVIEW)
    with pytest.raises(DomainError) as error:
        create_comment(UserFactory(), idea, text)
    assert codes(error) == (422, "validation_error")
    assert not Comment.objects.exists()


def test_the_limit_is_5000_characters():
    assert create_comment(UserFactory(), IdeaFactory(status=S.IN_REVIEW), "x" * 5000).pk


# --- Replies -----------------------------------------------------------------------------------


def test_a_reply_goes_under_any_comment_at_any_depth(idea):
    root = CommentFactory(idea=idea)
    child = create_comment(UserFactory(), idea, "Resposta.", root.pk)
    grandchild = create_comment(UserFactory(), idea, "Resposta da resposta.", child.pk)
    assert (child.parent, grandchild.parent) == (root, child)


def test_a_reply_must_be_to_a_comment_of_the_same_idea(idea):
    elsewhere = CommentFactory(idea=IdeaFactory(status=S.IN_REVIEW))
    with pytest.raises(DomainError) as error:
        create_comment(UserFactory(), idea, "Fora do lugar.", elsewhere.pk)
    assert codes(error) == (422, "validation_error")
    assert not Comment.objects.filter(idea=idea).exists()


def test_a_reply_to_a_comment_that_does_not_exist_is_refused(idea):
    import uuid

    with pytest.raises(DomainError) as error:
        create_comment(UserFactory(), idea, "Para ninguém.", uuid.uuid4())
    assert codes(error) == (422, "validation_error")


def test_replying_to_a_hidden_comment_is_allowed(idea):
    hidden = CommentFactory(idea=idea, is_hidden=True)
    assert create_comment(UserFactory(), idea, "Sobre o que sobrou.", hidden.pk).parent == hidden


# --- The tree ----------------------------------------------------------------------------------


def test_the_tree_nests_replies_oldest_first(idea):
    first = CommentFactory(idea=idea, text="primeiro")
    second = CommentFactory(idea=idea, text="segundo")
    reply = CommentFactory(idea=idea, parent=first, text="resposta 1")
    later = CommentFactory(idea=idea, parent=first, text="resposta 2")
    deep = CommentFactory(idea=idea, parent=reply, text="resposta da resposta")
    tree = comment_tree(UserFactory(), idea)
    assert [node.id for node in tree] == [first.pk, second.pk]
    assert [node.id for node in tree[0].replies] == [reply.pk, later.pk]
    assert [node.id for node in tree[0].replies[0].replies] == [deep.pk]
    assert tree[1].replies == []
    assert tree[0].replies[0].parent_id == first.pk and tree[0].parent_id is None


def test_the_tree_only_has_the_comments_of_this_idea(idea):
    CommentFactory(idea=IdeaFactory(status=S.IN_REVIEW))
    mine = CommentFactory(idea=idea)
    assert [node.id for node in comment_tree(UserFactory(), idea)] == [mine.pk]


def test_a_hidden_comment_has_no_text_or_author_but_keeps_its_replies(idea):
    hidden = CommentFactory(idea=idea, is_hidden=True, text="ofensivo")
    reply = CommentFactory(idea=idea, parent=hidden)
    [node] = comment_tree(UserFactory(), idea)
    assert (node.id, node.hidden, node.author, node.text) == (hidden.pk, True, None, None)
    assert [child.id for child in node.replies] == [reply.pk]


def test_the_lab_sees_the_text_and_the_author_of_a_hidden_comment(idea):
    hidden = CommentFactory(idea=idea, is_hidden=True, text="ofensivo")
    [node] = comment_tree(UserFactory(lab=True), idea)
    assert (node.hidden, node.text, node.author) == (True, "ofensivo", hidden.author)


def test_not_even_the_author_of_a_hidden_comment_gets_it_back(idea):
    hidden = CommentFactory(idea=idea, is_hidden=True)
    [node] = comment_tree(hidden.author, idea)
    assert (node.text, node.author) == (None, None)


# --- E-mails (FR-043, FR-044, contracts/notifications.md) --------------------------------------


def test_the_author_is_told_of_a_comment_by_someone_else(idea):
    commenter = UserFactory(full_name="Maria Souza")
    create_comment(commenter, idea, "Gostei muito.")
    [notification] = Notification.objects.all()
    assert (notification.reason, notification.recipient) == ("NEW_COMMENT", idea.author)
    assert notification.idea == idea
    assert idea.title in notification.subject
    assert "Maria Souza" in notification.body_text
    assert "Gostei muito." in notification.body_text
    assert f"/ideias/{idea.pk}" in notification.body_text


def test_the_excerpt_has_at_most_300_characters(idea):
    create_comment(UserFactory(), idea, "a" * 290 + "b" * 10 + "c" * 100)
    body = Notification.objects.get().body_text
    assert "a" * 290 + "b" * 10 in body
    assert "ccc" not in body


def test_nobody_is_told_of_their_own_comment(idea):
    create_comment(idea.author, idea, "Esclarecendo.")
    assert not Notification.objects.exists()


def test_a_reply_tells_the_author_of_the_comment(idea):
    parent = CommentFactory(idea=idea)
    replier = UserFactory(full_name="Paulo Lima")
    create_comment(replier, idea, "Concordo.", parent.pk)
    assert emails() == sorted(
        [("NEW_COMMENT", idea.author.pk), ("NEW_REPLY", parent.author.pk)], key=str
    )
    reply = Notification.objects.get(reason="NEW_REPLY")
    assert reply.recipient == parent.author
    assert "Paulo Lima" in reply.body_text and "Concordo." in reply.body_text


def test_nobody_is_told_of_a_reply_to_themselves(idea):
    parent = CommentFactory(idea=idea)
    create_comment(parent.author, idea, "Complemento.", parent.pk)
    assert emails() == [("NEW_COMMENT", idea.author.pk)]


def test_the_author_replying_to_a_commenter_only_tells_the_commenter(idea):
    parent = CommentFactory(idea=idea)
    create_comment(idea.author, idea, "Obrigado.", parent.pk)
    assert emails() == [("NEW_REPLY", parent.author.pk)]


def test_the_author_answered_in_their_own_comment_gets_only_the_reply_e_mail(idea):
    """The same person would get NEW_COMMENT and NEW_REPLY for one comment: only NEW_REPLY."""
    parent = CommentFactory(idea=idea, author=idea.author)
    create_comment(UserFactory(), idea, "Sobre o seu ponto.", parent.pk)
    [notification] = Notification.objects.all()
    assert (notification.reason, notification.recipient) == ("NEW_REPLY", idea.author)


def test_a_reply_to_a_comment_by_the_author_by_someone_else_is_one_e_mail_each(idea):
    parent = CommentFactory(idea=idea)
    create_comment(UserFactory(), idea, "Primeira.", parent.pk)
    create_comment(UserFactory(), idea, "Segunda.", parent.pk)
    assert Notification.objects.filter(reason="NEW_REPLY").count() == 2
    assert Notification.objects.filter(reason="NEW_COMMENT").count() == 2


def test_an_inactive_person_is_not_told(idea):
    parent = CommentFactory(idea=idea, author=UserFactory(is_active=False))
    create_comment(UserFactory(), idea, "Olá?", parent.pk)
    assert emails() == [("NEW_COMMENT", idea.author.pk)]


def test_a_refused_comment_sends_nothing():
    idea = IdeaFactory(status=S.ARCHIVED)
    with pytest.raises(DomainError):
        create_comment(UserFactory(), idea, "Tarde.")
    assert not Notification.objects.exists()
