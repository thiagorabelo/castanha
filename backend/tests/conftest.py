import contextlib

import pytest
from django.contrib.sessions.models import Session
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import Client

from tests.factories import AttachmentFactory, UserFactory
from tests.support.oidc import FakeProvider


@pytest.fixture(autouse=True)
def _stable_settings(settings):
    """Tests must not depend on the developer's .env."""
    settings.APP_BASE_URL = "http://localhost:8080"
    settings.LAB_INITIAL_MEMBERS = []
    settings.EMERGENCY_ADMIN_USERS = []
    settings.AI_ENABLED = False


TEST_BUCKET = "castanha-tests"


@pytest.fixture(scope="session")
def _test_bucket():
    """The Compose's real storage, in a bucket of its own: the cleaning job deletes orphans."""
    from storages.backends.s3 import S3Storage

    bucket = S3Storage(bucket_name=TEST_BUCKET).bucket
    with contextlib.suppress(bucket.meta.client.exceptions.BucketAlreadyOwnedByYou):
        bucket.create()
    return bucket


@pytest.fixture
def storage(settings, _test_bucket):
    _test_bucket.objects.delete()
    settings.STORAGES = {
        **settings.STORAGES,
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {"bucket_name": TEST_BUCKET},
        },
    }
    return _test_bucket


def stored_keys(bucket):
    return {item.key for item in bucket.objects.all()}


@pytest.fixture
def attach(storage):
    """Creates an attachment with its file in the storage."""

    def create(idea, content=b"0123456789", **fields):
        attachment = AttachmentFactory(idea=idea, size_bytes=len(content), **fields)
        default_storage.save(attachment.storage_key, ContentFile(content))
        return attachment

    return create


@pytest.fixture
def keycloak(settings, monkeypatch):
    return FakeProvider(settings, monkeypatch)


def logged_in(user):
    client = Client()
    client.force_login(user)
    client.user = user
    return client


def sessions_of(user):
    """Keys of the stored sessions signed in as `user`."""
    return {
        session.session_key
        for session in Session.objects.all()
        if session.get_decoded().get("_auth_user_id") == str(user.pk)
    }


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
