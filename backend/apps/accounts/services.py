"""Granting and revoking the Laboratório and Management roles (FR-004, FR-005, FR-102).

Every operation locks the rows of the Laboratório members first, always in the same order, so two
removals at the same time cannot leave the Laboratório without an active member.
"""

from django.db import transaction
from django.http import Http404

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
def revoke_roles_for_erasure(actor, subject):
    """Erasure of personal data (FR-102): every role goes, even from the last active member.

    `actor` is the IT person of the emergency panel. Returns whether the Laboratório was left
    without an active member, so the panel can warn about it.
    """
    members = _lock_lab_members()
    subject = _lock(subject.pk)
    was_last = _is_last_active_member(subject, members)
    for role, flag in FLAGS.items():
        if getattr(subject, flag):
            _record(subject, role, RoleGrant.Action.REVOKE, actor)
    return was_last
