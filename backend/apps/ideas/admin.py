"""Ideas and their status records in the emergency panel (FR-007, FR-089, research R11)."""

from django.contrib import admin

from apps.ideas.models import Idea, IdeaStatus, StatusChange


@admin.register(Idea)
class IdeaAdmin(admin.ModelAdmin):
    """The panel shows the author, as the exception of FR-007.

    Only drafts are deleted: a published idea keeps its votes, comments and audit records
    (FR-089, FR-103). Personal data in it is removed by editing the texts.
    """

    list_display = ["title", "status", "author_name", "published_at", "is_hidden"]
    list_filter = ["status", "is_hidden", "author_revealed"]
    search_fields = ["title"]
    date_hierarchy = "created_at"
    raw_id_fields = ["author"]
    list_select_related = ["author"]
    readonly_fields = ["author_name", "vote_count", "vote_sum", "created_at", "updated_at"]

    @admin.display(description="autor")
    def author_name(self, obj):
        return obj.author.full_name

    def has_delete_permission(self, request, obj=None):
        return obj is None or obj.status == IdeaStatus.DRAFT


class PermanentRecordAdmin(admin.ModelAdmin):
    """Audit record: only the justification is corrected, to take personal data out (FR-102)."""

    def get_readonly_fields(self, request, obj=None):
        return [f.name for f in self.model._meta.fields if f.name != "justification"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StatusChange)
class StatusChangeAdmin(PermanentRecordAdmin):
    list_display = ["created_at", "idea", "from_status", "to_status", "actor_role", "is_revert"]
    list_filter = ["to_status", "actor_role", "is_revert"]
    list_select_related = ["idea"]
