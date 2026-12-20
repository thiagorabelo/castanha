"""Attachments in the emergency panel: viewed and deleted, never served (FR-021, FR-089)."""

from django.contrib import admin

from apps.attachments.models import Attachment


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    """Deleting one also removes its file after the commit (apps/attachments/signals.py)."""

    list_display = ["display_name", "original_name", "kind", "size_bytes", "idea", "created_at"]
    list_filter = ["kind"]
    raw_id_fields = ["idea"]
    fields = [
        "idea",
        "original_name",
        "display_name",
        "mime_type",
        "kind",
        "size_bytes",
        "metadata_stripped",
        "created_at",
    ]
    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
