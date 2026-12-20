"""`GET /users` and `/roles/*` (T109; contracts/api.md, "Perfis"; FR-004, FR-005)."""

import pytest

from apps.accounts.models import RoleGrant
from tests.conftest import logged_in
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db
JSON = "application/json"
USER_KEYS = {"id", "name", "email", "is_lab", "is_management", "is_active"}


def code(response):
    return response.status_code, response.json()["code"]


@pytest.fixture(params=["server", "management"])
def not_lab(request):
    return logged_in(UserFactory(management=request.param == "management"))


# --- GET /users ----------------------------------------------------------------------------------


def search(client, q):
    return client.get("/api/v1/users", {"q": q})


def found(response):
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == len(body["items"])
    return {item["name"] for item in body["items"]}


def test_users_are_found_by_name_without_accents(lab_client):
    UserFactory(full_name="João Araújo", username="jaraujo")
    UserFactory(full_name="Maria Lima", username="mlima")
    assert found(search(lab_client, "joao ARAUJO")) == {"João Araújo"}
    assert found(search(lab_client, "Araú")) == {"João Araújo"}


def test_users_are_found_by_login(lab_client):
    UserFactory(full_name="Maria Lima", username="mlima")
    assert found(search(lab_client, "MLIM")) == {"Maria Lima"}


def test_inactive_users_are_not_found(lab_client):
    UserFactory(full_name="Paulo Inativo", is_active=False)
    assert found(search(lab_client, "Paulo")) == set()


def test_user_items_have_the_contract_fields(lab_client):
    UserFactory(full_name="Maria Lima", management=True)
    [item] = search(lab_client, "Maria").json()["items"]
    assert set(item) == USER_KEYS
    assert (item["is_lab"], item["is_management"], item["is_active"]) == (False, True, True)


def test_users_are_paginated(lab_client):
    for n in range(3):
        UserFactory(full_name=f"Servidora {n}")
    body = lab_client.get("/api/v1/users", {"q": "Servidora", "limit": 2}).json()
    assert (len(body["items"]), body["count"]) == (2, 3)


def test_user_search_is_for_the_lab(not_lab):
    assert code(search(not_lab, "a")) == (403, "forbidden")


# --- GET /roles/{role} --------------------------------------------------------------------------


@pytest.mark.parametrize(("role", "flag"), [("lab", "is_lab"), ("management", "is_management")])
def test_members_include_the_inactive_ones(lab_client, role, flag):
    active = UserFactory(**{flag: True})
    inactive = UserFactory(**{flag: True}, is_active=False)
    UserFactory()
    response = lab_client.get(f"/api/v1/roles/{role}")
    assert response.status_code == 200
    members = {item["id"]: item for item in response.json()}
    expected = {str(active.pk), str(inactive.pk)}
    if role == "lab":
        expected.add(str(lab_client.user.pk))
    assert members.keys() == expected
    assert members[str(inactive.pk)]["is_active"] is False
    assert set(members[str(active.pk)]) == USER_KEYS


@pytest.mark.parametrize("role", ["lab", "management"])
def test_members_are_for_the_lab(not_lab, role):
    assert code(not_lab.get(f"/api/v1/roles/{role}")) == (403, "forbidden")


def test_unknown_role_is_not_found(lab_client):
    assert lab_client.get("/api/v1/roles/admin").status_code == 404


# --- POST /roles/{role} --------------------------------------------------------------------------


@pytest.mark.parametrize(("role", "flag"), [("lab", "is_lab"), ("management", "is_management")])
def test_grant(lab_client, role, flag):
    subject = UserFactory()
    response = lab_client.post(f"/api/v1/roles/{role}", {"user_id": str(subject.pk)}, JSON)
    assert response.status_code == 201
    assert response.json()["id"] == str(subject.pk) and response.json()[flag] is True
    assert RoleGrant.objects.filter(subject=subject, action="GRANT").count() == 1


def test_grant_to_an_inactive_user(lab_client):
    subject = UserFactory(is_active=False)
    response = lab_client.post("/api/v1/roles/management", {"user_id": str(subject.pk)}, JSON)
    assert code(response) == (409, "user_inactive")


def test_grant_to_a_missing_user(lab_client):
    response = lab_client.post(
        "/api/v1/roles/management", {"user_id": str(UserFactory.build().pk)}, JSON
    )
    assert code(response) == (404, "not_found")


def test_grant_validates_the_body(lab_client):
    assert lab_client.post("/api/v1/roles/lab", {"user_id": "x"}, JSON).status_code == 422


@pytest.mark.parametrize("role", ["lab", "management"])
def test_grant_is_for_the_lab(not_lab, role):
    subject = UserFactory()
    response = not_lab.post(f"/api/v1/roles/{role}", {"user_id": str(subject.pk)}, JSON)
    assert code(response) == (403, "forbidden")
    assert not RoleGrant.objects.exists()


# --- DELETE /roles/{role}/{uid} ------------------------------------------------------------------


@pytest.mark.parametrize(("role", "flag"), [("lab", "is_lab"), ("management", "is_management")])
def test_revoke(lab_client, role, flag):
    subject = UserFactory(**{flag: True})
    response = lab_client.delete(f"/api/v1/roles/{role}/{subject.pk}")
    assert response.status_code == 204
    subject.refresh_from_db()
    assert getattr(subject, flag) is False
    assert RoleGrant.objects.get(subject=subject).action == "REVOKE"


def test_the_last_active_member_stays(lab_client):
    UserFactory(lab=True, is_active=False)
    response = lab_client.delete(f"/api/v1/roles/lab/{lab_client.user.pk}")
    assert code(response) == (409, "last_lab_member")


def test_revoke_of_a_missing_user(lab_client):
    response = lab_client.delete(f"/api/v1/roles/management/{UserFactory.build().pk}")
    assert code(response) == (404, "not_found")


@pytest.mark.parametrize("role", ["lab", "management"])
def test_revoke_is_for_the_lab(not_lab, role):
    subject = UserFactory(is_lab=True, is_management=True)
    UserFactory(lab=True)
    assert code(not_lab.delete(f"/api/v1/roles/{role}/{subject.pk}")) == (403, "forbidden")
