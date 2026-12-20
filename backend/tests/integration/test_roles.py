"""Granting and revoking the Laboratório and Management roles (T107; FR-004, FR-005, FR-102)."""

import threading

import pytest
from django.db import connection

from apps.accounts.models import RoleGrant, User
from apps.accounts.services import grant_role, revoke_role, revoke_roles_for_erasure
from config.errors import DomainError
from tests.conftest import logged_in
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db
Role = RoleGrant.Role
Action = RoleGrant.Action


@pytest.fixture
def lab():
    return UserFactory(lab=True)


def refused(call, *args):
    with pytest.raises(DomainError) as error:
        call(*args)
    return error.value.status, error.value.code


def flags(user):
    user.refresh_from_db()
    return user.is_lab, user.is_management


@pytest.mark.parametrize(
    ("role", "expected"), [(Role.MANAGEMENT, (False, True)), (Role.LAB, (True, False))]
)
def test_granting_records_who_to_whom_and_when(lab, role, expected):
    subject = UserFactory()
    grant = grant_role(lab, subject, role)
    assert flags(subject) == expected
    assert RoleGrant.objects.get(subject=subject) == grant
    assert (grant.role, grant.action, grant.actor) == (role, Action.GRANT, lab)
    assert grant.created_at is not None


@pytest.mark.parametrize("role", Role)
def test_revoking_records_it(lab, role):
    subject = UserFactory(is_lab=True, is_management=True)
    revocation = revoke_role(lab, subject, role)
    assert (revocation.role, revocation.action, revocation.actor) == (role, Action.REVOKE, lab)
    assert flags(subject) == (role != Role.LAB, role != Role.MANAGEMENT)


def test_granting_a_held_role_or_revoking_a_missing_one_changes_nothing(lab):
    subject = UserFactory(management=True)
    assert grant_role(lab, subject, Role.MANAGEMENT) is None
    assert revoke_role(lab, subject, Role.LAB) is None
    assert not RoleGrant.objects.exists()


@pytest.mark.parametrize("role", Role)
def test_an_inactive_user_gets_no_role(lab, role):
    subject = UserFactory(is_active=False)
    assert refused(grant_role, lab, subject, role) == (409, "user_inactive")
    assert flags(subject) == (False, False)
    assert not RoleGrant.objects.exists()


@pytest.mark.parametrize("who", ["server", "management", "inactive_lab"])
def test_only_active_lab_members_manage_roles(who):
    actor = {
        "server": UserFactory(),
        "management": UserFactory(management=True),
        "inactive_lab": UserFactory(lab=True, is_active=False),
    }[who]
    UserFactory(lab=True)  # someone else keeps the Laboratório alive
    subject = UserFactory(management=True)
    assert refused(grant_role, actor, UserFactory(), Role.MANAGEMENT) == (403, "forbidden")
    assert refused(revoke_role, actor, subject, Role.MANAGEMENT) == (403, "forbidden")
    assert not RoleGrant.objects.exists()


def test_the_change_applies_on_the_next_request(lab):
    member = UserFactory(lab=True)
    client = logged_in(member)
    assert client.get("/api/v1/roles/lab").status_code == 200
    revoke_role(lab, member, Role.LAB)
    assert client.get("/api/v1/roles/lab").status_code == 403
    grant_role(lab, member, Role.LAB)
    assert client.get("/api/v1/roles/lab").status_code == 200


def test_a_member_may_remove_themselves(lab):
    UserFactory(lab=True)
    revoke_role(lab, lab, Role.LAB)
    assert flags(lab) == (False, False)


def test_the_last_active_member_cannot_be_removed(lab):
    assert refused(revoke_role, lab, lab, Role.LAB) == (409, "last_lab_member")
    assert flags(lab) == (True, False)
    assert not RoleGrant.objects.exists()


def test_inactive_members_do_not_count(lab):
    inactive = UserFactory(lab=True, is_active=False)
    assert refused(revoke_role, lab, lab, Role.LAB) == (409, "last_lab_member")
    revoke_role(lab, inactive, Role.LAB)  # removing an inactive member is always allowed
    assert flags(inactive) == (False, False)


def test_removing_another_member_keeps_the_rule(lab):
    other = UserFactory(lab=True)
    revoke_role(lab, other, Role.LAB)
    assert refused(revoke_role, lab, lab, Role.LAB) == (409, "last_lab_member")


# --- Erasure of personal data (FR-102) ----------------------------------------------------------


def test_erasure_removes_every_role_even_of_the_last_active_member():
    member = UserFactory(lab=True, management=True)
    it_person = UserFactory()
    assert revoke_roles_for_erasure(it_person, member) is True
    assert flags(member) == (False, False)
    revocations = RoleGrant.objects.filter(subject=member, action=Action.REVOKE)
    assert sorted(revocations.values_list("role", flat=True)) == [Role.LAB, Role.MANAGEMENT]
    assert {grant.actor for grant in revocations} == {it_person}


def test_erasure_tells_whether_it_left_the_lab_without_active_members():
    UserFactory(lab=True)
    member = UserFactory(lab=True)
    assert revoke_roles_for_erasure(UserFactory(), member) is False
    plain = UserFactory()
    assert revoke_roles_for_erasure(UserFactory(), plain) is False
    assert not RoleGrant.objects.filter(subject=plain).exists()


# --- Concurrency ---------------------------------------------------------------------------------


@pytest.mark.django_db(transaction=True)
def test_concurrent_self_removals_never_empty_the_lab():
    members = [UserFactory(lab=True), UserFactory(lab=True)]
    start = threading.Barrier(len(members))
    outcomes = []

    def leave(member):
        try:
            start.wait()
            revoke_role(member, member, Role.LAB)
            outcomes.append("removed")
        except DomainError as error:
            outcomes.append(error.code)
        finally:
            connection.close()

    threads = [threading.Thread(target=leave, args=(member,)) for member in members]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(outcomes) == ["last_lab_member", "removed"]
    assert User.objects.filter(is_lab=True, is_active=True).count() == 1
    assert RoleGrant.objects.count() == 1
