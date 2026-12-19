import factory
from django.utils import timezone

from apps.accounts.models import AccessRefusal, RoleGrant, User
from apps.ai_evaluation.models import AIEvaluation
from apps.attachments.models import Attachment
from apps.community.models import Comment, Vote
from apps.ideas.models import ActorRole, Idea, IdeaStatus, StatusChange


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    class Params:
        lab = factory.Trait(is_lab=True)
        management = factory.Trait(is_management=True)

    oidc_sub = factory.Sequence(lambda n: f"sub-{n}")
    username = factory.Sequence(lambda n: f"pessoa{n}")
    full_name = factory.Sequence(lambda n: f"Pessoa Número {n}")
    email = factory.LazyAttribute(lambda o: f"{o.username}@tre-pi.example")
    password = "!"  # unusable, as in production


class RoleGrantFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = RoleGrant

    subject = factory.SubFactory(UserFactory)
    role = RoleGrant.Role.LAB
    action = RoleGrant.Action.GRANT


class AccessRefusalFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AccessRefusal

    email = factory.Sequence(lambda n: f"externo{n}@fora.example")


class IdeaFactory(factory.django.DjangoModelFactory):
    """A draft by default; pass `status` for any published state."""

    class Meta:
        model = Idea

    author = factory.SubFactory(UserFactory)
    title = factory.Sequence(lambda n: f"Ideia {n}")
    description = "Descrição da ideia."
    status = IdeaStatus.DRAFT
    published_at = factory.LazyAttribute(
        lambda o: None if o.status == IdeaStatus.DRAFT else timezone.now()
    )
    author_revealed = factory.LazyAttribute(
        lambda o: o.status not in (IdeaStatus.DRAFT, IdeaStatus.IN_REVIEW)
    )
    revealed_at = factory.LazyAttribute(lambda o: timezone.now() if o.author_revealed else None)


class StatusChangeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = StatusChange

    idea = factory.SubFactory(IdeaFactory, status=IdeaStatus.REVIEW_CLOSED)
    from_status = IdeaStatus.IN_REVIEW
    to_status = IdeaStatus.REVIEW_CLOSED
    actor = factory.SubFactory(UserFactory, lab=True)
    actor_role = ActorRole.LAB
    actor_is_author = False


class AttachmentFactory(factory.django.DjangoModelFactory):
    """Only the record; see `attach` in conftest.py for one with its file in the storage."""

    class Meta:
        model = Attachment

    idea = factory.SubFactory(IdeaFactory)
    storage_key = factory.Sequence(lambda n: f"attachments/{n}")
    original_name = "proposta.pdf"
    display_name = factory.Sequence(lambda n: f"anexo-{n:08x}.pdf")
    mime_type = "application/pdf"
    kind = Attachment.Kind.PDF
    size_bytes = 10
    metadata_stripped = factory.LazyAttribute(lambda o: o.kind != Attachment.Kind.VIDEO)


class AIEvaluationFactory(factory.django.DjangoModelFactory):
    """Waiting by default; `done=True` for a finished one."""

    class Meta:
        model = AIEvaluation

    class Params:
        done = factory.Trait(
            status=AIEvaluation.Status.DONE,
            cost_score=4,
            feasibility_score=3,
            execution_score=0,
            suggestions="Detalhe os custos.",
            completed_at=factory.LazyFunction(timezone.now),
        )

    idea = factory.SubFactory(IdeaFactory)
    evaluated_version = factory.LazyAttribute(lambda o: o.idea.content_version)
    model_name = "stub-model"


class VoteFactory(factory.django.DjangoModelFactory):
    """Only the record: it does not touch the totals of the idea (use `cast_vote` for that)."""

    class Meta:
        model = Vote

    idea = factory.SubFactory(IdeaFactory, status=IdeaStatus.IN_REVIEW)
    voter = factory.SubFactory(UserFactory)
    stars = 3


class CommentFactory(factory.django.DjangoModelFactory):
    """Only the record: no e-mail is written (use `create_comment` for that)."""

    class Meta:
        model = Comment

    idea = factory.SubFactory(IdeaFactory, status=IdeaStatus.IN_REVIEW)
    author = factory.SubFactory(UserFactory)
    text = factory.Sequence(lambda n: f"Comentário {n}")
