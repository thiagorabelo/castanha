"""Deleted files leave the storage (T044; FR-021)."""

from datetime import timedelta

import pytest
from django.db import transaction
from django.utils import timezone

from apps.attachments import storage as attachment_storage
from apps.attachments.tasks import delete_orphan_files
from apps.ideas.services import delete_idea
from tests.conftest import stored_keys
from tests.factories import IdeaFactory


@pytest.mark.django_db(transaction=True)
def test_removed_after_the_commit(attach, storage):
    attachment = attach(IdeaFactory())
    with transaction.atomic():
        attachment.delete()
        assert len(stored_keys(storage)) == 1
    assert stored_keys(storage) == set()


@pytest.mark.django_db(transaction=True)
def test_kept_when_the_deletion_is_undone(attach, storage):
    attachment = attach(IdeaFactory())
    with pytest.raises(RuntimeError), transaction.atomic():
        attachment.delete()
        raise RuntimeError
    assert len(stored_keys(storage)) == 1


@pytest.mark.django_db(transaction=True)
def test_removed_with_the_draft(attach, storage):
    idea = IdeaFactory()
    attach(idea)
    attach(idea)
    kept = attach(IdeaFactory())
    delete_idea(idea.author, idea)
    assert stored_keys(storage) == {kept.storage_key}


@pytest.mark.django_db(transaction=True)
def test_daily_job_retries_what_failed(attach, storage, monkeypatch):
    kept = attach(IdeaFactory())
    lost = attach(IdeaFactory())
    storage.put_object(Key="other/file", Body=b"x")  # not ours

    def down(key):
        raise ConnectionError

    with monkeypatch.context() as patch:
        patch.setattr(attachment_storage, "delete", down)
        lost.idea.delete()  # the action does not fail
    everything = {kept.storage_key, lost.storage_key, "other/file"}
    assert stored_keys(storage) == everything

    delete_orphan_files()
    assert stored_keys(storage) == everything  # younger than an hour: may be an upload going on

    later = timezone.now() + timedelta(minutes=61)
    monkeypatch.setattr("apps.attachments.tasks.timezone.now", lambda: later)
    delete_orphan_files()
    assert stored_keys(storage) == {kept.storage_key, "other/file"}


def test_the_job_is_scheduled_daily(settings):
    [entry] = [
        entry
        for entry in settings.CELERY_BEAT_SCHEDULE.values()
        if entry["task"] == "apps.attachments.tasks.delete_orphan_files"
    ]
    assert entry["schedule"].remaining_estimate(timezone.now()) <= timedelta(days=1)
