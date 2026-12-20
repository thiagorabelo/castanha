from django.apps import AppConfig


class AttachmentsConfig(AppConfig):
    name = "apps.attachments"

    def ready(self):
        from apps.attachments import signals  # noqa: F401
