"""Curation and moderation routes (contracts/api.md, "Curadoria e moderação")."""

from uuid import UUID

from django.http import Http404
from ninja import Router

from apps.community.models import Comment
from apps.community.schemas import CommentOut
from apps.community.services import comment_node
from apps.curation import services
from apps.curation.schemas import (
    JustificationIn,
    OptionalJustificationIn,
    StatusChangeOut,
    TransitionIn,
)
from apps.ideas import lifecycle
from apps.ideas.schemas import IdeaDetailOut
from apps.ideas.services import get_visible_idea
from config.errors import DomainError

router = Router()


def _lab_idea(request, idea_id):
    """The role is checked first, so someone else learns nothing about the idea."""
    if not request.user.is_lab:
        raise DomainError(403, "forbidden", "Só o Laboratório de Inovação faz a curadoria.")
    return get_visible_idea(request.user, idea_id)


def _lab_comment(request, comment_id):
    if not request.user.is_lab:
        raise DomainError(403, "forbidden", "Só o Laboratório de Inovação modera conteúdo.")
    comment = Comment.objects.select_related("author").filter(pk=comment_id).first()
    if comment is None:
        raise Http404
    get_visible_idea(request.user, comment.idea_id)
    return comment


# --- Status (FR-070 to FR-073, FR-088) -----------------------------------------------------------


@router.post("/ideas/{uuid:idea_id}/transitions", response=IdeaDetailOut)
def post_transition(request, idea_id: UUID, data: TransitionIn):
    """The Laboratório, and Management for the prioritization (FR-071, FR-086, FR-087)."""
    user = request.user
    if not (user.is_lab or user.is_management):
        raise DomainError(403, "forbidden", "Seu perfil não permite mudar o status de ideias.")
    idea = get_visible_idea(user, idea_id)
    role = lifecycle.resolve_role(user, idea, data.to_status, data.as_role)
    lifecycle.transition(idea, data.to_status, user, role)
    return idea


@router.post("/ideas/{uuid:idea_id}/transitions/revert", response=IdeaDetailOut)
def post_revert(request, idea_id: UUID, data: JustificationIn):
    idea = _lab_idea(request, idea_id)
    lifecycle.revert(idea, request.user, data.justification)
    return idea


@router.get("/ideas/{uuid:idea_id}/status-history", response=list[StatusChangeOut])
def get_status_history(request, idea_id: UUID):
    idea = _lab_idea(request, idea_id)
    return idea.status_changes.select_related("actor").order_by("created_at")


# --- Moderation (FR-074 to FR-079) --------------------------------------------------------------


@router.post("/ideas/{uuid:idea_id}/hide", response=IdeaDetailOut)
def hide_idea(request, idea_id: UUID, data: JustificationIn):
    idea = _lab_idea(request, idea_id)
    services.hide_idea(request.user, idea, data.justification)
    return idea


@router.post("/ideas/{uuid:idea_id}/restore", response=IdeaDetailOut)
def restore_idea(request, idea_id: UUID, data: OptionalJustificationIn | None = None):
    idea = _lab_idea(request, idea_id)
    services.restore_idea(request.user, idea, data.justification if data else None)
    return idea


@router.post("/comments/{uuid:comment_id}/hide", response=CommentOut)
def hide_comment(request, comment_id: UUID, data: JustificationIn):
    comment = _lab_comment(request, comment_id)
    services.hide_comment(request.user, comment, data.justification)
    return comment_node(request.user, comment)


@router.post("/comments/{uuid:comment_id}/restore", response=CommentOut)
def restore_comment(request, comment_id: UUID, data: OptionalJustificationIn | None = None):
    comment = _lab_comment(request, comment_id)
    services.restore_comment(request.user, comment, data.justification if data else None)
    return comment_node(request.user, comment)
