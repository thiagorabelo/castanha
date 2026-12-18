import factory
from django.utils import timezone

from apps.accounts.models import AccessRefusal, RoleGrant, User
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
