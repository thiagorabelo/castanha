import pytest
from django.test import Client

from tests.factories import UserFactory
from tests.support.oidc import FakeProvider


@pytest.fixture(autouse=True)
def _stable_settings(settings):
    """Tests must not depend on the developer's .env."""
    settings.APP_BASE_URL = "http://localhost:8080"
    settings.LAB_INITIAL_MEMBERS = []
    settings.EMERGENCY_ADMIN_USERS = []


@pytest.fixture
def keycloak(settings, monkeypatch):
    return FakeProvider(settings, monkeypatch, "keycloak")


@pytest.fixture
def google(settings, monkeypatch):
    return FakeProvider(settings, monkeypatch, "google")


def logged_in(user):
    client = Client()
    client.force_login(user)
    client.user = user
    return client


@pytest.fixture
def user_client(db):
    return logged_in(UserFactory())


@pytest.fixture
def lab_client(db):
    return logged_in(UserFactory(lab=True))


@pytest.fixture
def management_client(db):
    return logged_in(UserFactory(management=True))


@pytest.fixture
def emergency_client(db, settings):
    user = UserFactory()
    settings.EMERGENCY_ADMIN_USERS = [user.email]
    return logged_in(user)
