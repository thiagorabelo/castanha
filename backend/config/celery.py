"""Celery application: default queue plus the `ai` queue (research R3)."""

import os
from logging.config import dictConfig

from celery import Celery
from celery.signals import setup_logging

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("castanha")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@setup_logging.connect
def use_django_logging(**kwargs):
    """Being connected also stops Celery from installing its own, unfiltered handlers."""
    from django.conf import settings

    dictConfig(settings.LOGGING)
