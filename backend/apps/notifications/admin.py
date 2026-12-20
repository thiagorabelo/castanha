from django.contrib import admin

from apps.notifications.models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Nothing here sends e-mail; deleting is how a message is withdrawn (FR-094, FR-102)."""

    list_display = ["created_at", "reason", "recipient_name", "status", "sent_at"]
    list_filter = ["reason", "status"]
    raw_id_fields = ["recipient", "idea"]
    list_select_related = ["recipient"]
    fields = [
        "recipient",
        "reason",
        "idea",
        "subject",
        "body_text",
        "status",
        "attempts",
        "last_error",
        "created_at",
        "sent_at",
    ]
    readonly_fields = [name for name in fields if name not in {"subject", "body_text"}]

    @admin.display(description="destinatário")
    def recipient_name(self, obj):
        return obj.recipient.full_name

    def has_add_permission(self, request):
        return False
