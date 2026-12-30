"""Votes and comments in the admin (FR-089, FR-303, FR-305, research R8)."""

from django import forms
from django.contrib import admin

from apps.community.models import Comment, Vote
from apps.community.services import refresh_vote_totals


class VoteForm(forms.ModelForm):
    stars = forms.IntegerField(min_value=1, max_value=5, label="estrelas")

    class Meta:
        model = Vote
        fields = ["idea", "voter", "stars"]


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    """Shows the stars (only here, FR-303) and keeps the totals of the idea right."""

    form = VoteForm
    list_display = ["idea", "voter_name", "stars", "updated_at"]
    ordering = ["-updated_at", "-pk"]
    raw_id_fields = ["idea", "voter"]
    list_select_related = ["voter"]
    readonly_fields = ["updated_at"]

    @admin.display(description="votante")
    def voter_name(self, obj):
        return obj.voter.full_name

    def save_model(self, request, obj, form, change):
        ideas = {obj.idea_id}
        if change:
            ideas |= set(Vote.objects.filter(pk=obj.pk).values_list("idea_id", flat=True))
        super().save_model(request, obj, form, change)
        refresh_vote_totals(ideas)

    def delete_model(self, request, obj):
        super().delete_model(request, obj)
        refresh_vote_totals([obj.idea_id])

    def delete_queryset(self, request, queryset):
        ideas = set(queryset.values_list("idea_id", flat=True))
        super().delete_queryset(request, queryset)
        refresh_vote_totals(ideas)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """Never deleted, to keep replies and moderation records; the text is edited (FR-089)."""

    list_display = ["created_at", "idea", "author_name", "is_hidden"]
    list_filter = ["is_hidden"]
    search_fields = ["text"]
    raw_id_fields = ["idea", "author", "parent"]
    list_select_related = ["author"]
    readonly_fields = ["created_at"]

    @admin.display(description="autor")
    def author_name(self, obj):
        return obj.author.full_name

    def has_delete_permission(self, request, obj=None):
        return False
