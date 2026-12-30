"""Granting and revoking the Laboratório and Management roles (FR-004, FR-005, FR-102, FR-306).

Every operation locks the rows of the Laboratório members first, always in the same order, so two
removals at the same time cannot leave the Laboratório without an active member.
"""

from django.conf import settings
from django.contrib.auth import SESSION_KEY
from django.contrib.sessions.models import Session
from django.db import transaction
from django.http import Http404
from django.utils import timezone

from apps.accounts.models import RoleGrant, User
from config.errors import DomainError

Role = RoleGrant.Role
FLAGS = {Role.LAB: "is_lab", Role.MANAGEMENT: "is_management"}


class LastLabMember(DomainError):
    def __init__(self):
        super().__init__(
            409,
            "last_lab_member",
            "O Laboratório de Inovação precisa de pelo menos um membro ativo. "
            "Inclua outra pessoa antes de fazer esta remoção.",
        )


def _lock_lab_members():
    """Locks and returns the current members. A row changed meanwhile is read again."""
    return list(User.objects.select_for_update().filter(is_lab=True).order_by("pk"))


def _lock(user_id):
    user = User.objects.select_for_update().filter(pk=user_id).first()
    if user is None:
        raise Http404
    return user


def _require_active_lab(actor, members):
    """The actor is read from the locked rows: a stale object must not keep the role."""
    if not any(member.pk == actor.pk and member.is_active for member in members):
        raise DomainError(403, "forbidden", "Só o Laboratório de Inovação administra perfis.")


def _record(subject, role, action, actor):
    setattr(subject, FLAGS[role], action == RoleGrant.Action.GRANT)
    subject.save(update_fields=[FLAGS[role]])
    return RoleGrant.objects.create(subject=subject, role=role, action=action, actor=actor)


def _is_last_active_member(subject, members):
    others = [m for m in members if m.is_active and m.pk != subject.pk]
    return subject.is_active and subject.is_lab and not others


@transaction.atomic
def grant_role(actor, subject, role):
    """Returns the new record, or None if the person already had the role."""
    _require_active_lab(actor, _lock_lab_members())
    subject = _lock(subject.pk)
    if not subject.is_active:
        raise DomainError(
            409, "user_inactive", "Esta pessoa está desativada e não pode receber perfis."
        )
    if getattr(subject, FLAGS[role]):
        return None
    return _record(subject, role, RoleGrant.Action.GRANT, actor)


@transaction.atomic
def revoke_role(actor, subject, role):
    """Returns the new record, or None if the person did not have the role.

    Members may remove themselves, but never the last active one (FR-005).
    """
    members = _lock_lab_members()
    _require_active_lab(actor, members)
    subject = _lock(subject.pk)
    if not getattr(subject, FLAGS[role]):
        return None
    if role == Role.LAB and _is_last_active_member(subject, members):
        raise LastLabMember
    return _record(subject, role, RoleGrant.Action.REVOKE, actor)


@transaction.atomic
def grant_lab_if_leaderless(user, email):
    """FR-306: a listed person who signs in recovers a Laboratório without active members.

    `email` is the one validated in this login; `user.email` may still be the previous one. Call it
    before writing to the row of `user`, or two logins could wait for each other (research R302).
    """
    if user.is_lab or email not in settings.LAB_INITIAL_MEMBERS:
        return
    if any(member.is_active for member in _lock_lab_members()):
        return
    # An empty Laboratório has no row to lock: the listed people are what simultaneous logins share.
    listed = User.objects.select_for_update().filter(email__in=settings.LAB_INITIAL_MEMBERS)
    list(listed.order_by("pk"))
    if User.objects.filter(is_lab=True, is_active=True).exists():
        return
    subject = _lock(user.pk)
    if subject.is_active:
        _record(subject, Role.LAB, RoleGrant.Action.GRANT, actor=None)
        user.is_lab = True


@transaction.atomic
def revoke_roles_for_erasure(actor, subject):
    """Erasure of personal data (FR-102): every role goes, even from the last active member.

    `actor` is the Laboratório member in the admin, who may be the subject too. Returns whether the
    Laboratório was left without an active member.
    """
    members = _lock_lab_members()
    subject = _lock(subject.pk)
    was_last = _is_last_active_member(subject, members)
    for role, flag in FLAGS.items():
        if getattr(subject, flag):
            _record(subject, role, RoleGrant.Action.REVOKE, actor)
    return was_last


# --- Admin (FR-005, FR-305, research R301) ----------------------------------------------------


class InactiveSubject(DomainError):
    def __init__(self):
        super().__init__(
            409, "user_inactive", "Esta pessoa está desativada e não pode receber perfis."
        )


@transaction.atomic
def set_roles_from_admin(actor, subject, wanted):
    """Applies `wanted` ({role: bool}) for the member in the admin, who may be the subject.

    The same rules of the Laboratório's screen hold: a record for each change, no role for an
    inactive person and never the last active member out (FR-005).
    """
    members = _lock_lab_members()
    subject = _lock(subject.pk)
    changes = {role: on for role, on in wanted.items() if getattr(subject, FLAGS[role]) != on}
    if any(changes.values()) and not subject.is_active:
        raise InactiveSubject
    if changes.get(Role.LAB) is False and _is_last_active_member(subject, members):
        raise LastLabMember
    for role, on in changes.items():
        _record(subject, role, RoleGrant.Action.GRANT if on else RoleGrant.Action.REVOKE, actor)
    return subject


def leaves_lab_without_active_member(users):
    """Whether deactivating or erasing all of `users` leaves the Laboratório without anyone."""
    active = set(User.objects.filter(is_lab=True, is_active=True).values_list("pk", flat=True))
    return bool(active) and active <= {user.pk for user in users}


def end_sessions(user):
    """Deletes the open sessions of `user` at once, with the ID token each keeps (FR-111).

    Sessions do not point to their user, so the ones still valid are decoded one by one: with
    about 2,000 people and sessions of 8 hours, the scan is small (research R2).
    """
    mine = [
        session.pk
        for session in Session.objects.filter(expire_date__gt=timezone.now()).iterator()
        if session.get_decoded().get(SESSION_KEY) == str(user.pk)
    ]
    Session.objects.filter(pk__in=mine).delete()


def neutral_identity(user):
    """Values that identify nobody, unique because they come from the id (research R14)."""
    return {
        "full_name": f"Usuário removido {user.pk.hex[:8]}",
        "username": f"removido-{user.pk}",
        "email": f"removido-{user.pk}@removido.invalid",
    }


@transaction.atomic
def erase_personal_data(actor, subject):
    """FR-102: neutral identity, deactivated, e-mails and drafts gone, roles removed.

    `oidc_sub` stays, so that the person is recognised and refused if she comes back. Published
    ideas, votes, comments and audit records stay, now pointing to the neutral values.
    """
    from apps.ideas.models import Idea, IdeaStatus
    from apps.notifications.models import Notification

    revoke_roles_for_erasure(actor, subject)
    subject = _lock(subject.pk)
    identity = neutral_identity(subject)
    for field, value in identity.items():
        setattr(subject, field, value)
    subject.is_active = False
    subject.save(update_fields=[*identity, "is_active"])
    Notification.objects.filter(recipient=subject).delete()
    # One by one, so each attachment's file leaves the storage after the commit (FR-021).
    for draft in Idea.objects.filter(author=subject, status=IdeaStatus.DRAFT):
        draft.delete()
    end_sessions(subject)
    return subject


@transaction.atomic
def release_email(subject):
    """FR-110: the e-mail and the login are freed for a new account; the rest stays.

    The roles stay too, without effect, because the person is deactivated.
    """
    from apps.notifications.models import Notification

    subject = _lock(subject.pk)
    identity = neutral_identity(subject)
    subject.username = identity["username"]
    subject.email = identity["email"]
    subject.is_active = False
    subject.save(update_fields=["username", "email", "is_active"])
    Notification.objects.filter(recipient=subject).exclude(status=Notification.Status.SENT).delete()
    end_sessions(subject)
    return subject
