"""Access refusals are deleted after their retention period (T159; FR-107, research R14)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import AccessRefusal
from apps.accounts.retention import delete_expired_access_refusals
from tests.factories import AccessRefusalFactory

pytestmark = pytest.mark.django_db


def refusal(days_old):
    item = AccessRefusalFactory()
    AccessRefusal.objects.filter(pk=item.pk).update(
        created_at=timezone.now() - timedelta(days=days_old)
    )
    return item


def test_deleted_after_the_period(settings):
    settings.ACCESS_REFUSAL_RETENTION_DAYS = 90
    refusal(91)
    refusal(365)
    kept = {refusal(89).pk, refusal(0).pk}
    assert delete_expired_access_refusals() == 2
    assert set(AccessRefusal.objects.values_list("pk", flat=True)) == kept


def test_the_period_is_configurable(settings):
    settings.ACCESS_REFUSAL_RETENTION_DAYS = 7
    refusal(8)
    kept = refusal(6)
    delete_expired_access_refusals()
    assert list(AccessRefusal.objects.all()) == [kept]


def test_nothing_to_delete():
    assert delete_expired_access_refusals() == 0
