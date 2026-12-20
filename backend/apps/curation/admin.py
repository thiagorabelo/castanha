from django.contrib import admin

from apps.curation.models import ModerationAction
from apps.ideas.admin import PermanentRecordAdmin


@admin.register(ModerationAction)
class ModerationActionAdmin(PermanentRecordAdmin):
    list_display = ["created_at", "action", "target_idea", "target_comment", "actor_is_author"]
    list_filter = ["action"]
