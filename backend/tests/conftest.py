import contextlib

import pytest
from django.apps import apps
from django.contrib.sessions.models import Session
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import connections
from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.test import Client

from apps.ai_evaluation.models import PromptVersion
from tests.factories import AttachmentFactory, UserFactory
from tests.support.oidc import FakeProvider
from tests.support.prompts import initial_text


@receiver(post_migrate, sender=apps.get_app_config("ai_evaluation"))
def _restore_the_first_prompt_version(using, **kwargs):
    """A test with `transaction=True` ends by emptying the tables, version 1 included (R305).

    Django sends this signal after that. Without this, `--reuse-db` would keep the database
    without the version that only the migration creates.
    """
    connection = connections[using]
    table = PromptVersion._meta.db_table
    if table not in connection.introspection.table_names():
        return
    versions = PromptVersion.objects.using(using)
    if versions.filter(pk=1).exists():
        return
    versions.create(number=1, text=initial_text(), is_active=True)
    with connection.cursor() as cursor:  # an explicit number does not move the sequence
        cursor.execute("SELECT pg_get_serial_sequence(%s, 'number')", [table])
        [sequence] = cursor.fetchone()
        cursor.execute(
            f"SELECT setval(%s, GREATEST(1, (SELECT last_value FROM {sequence})))",  # noqa: S608
            [sequence],
        )


@pytest.fixture(autouse=True)
def _stable_settings(settings):
    """Tests must not depend on the developer's .env."""
    settings.APP_BASE_URL = "http://localhost:8080"
    settings.LAB_INITIAL_MEMBERS = []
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
