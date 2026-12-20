from typing import Annotated
from uuid import UUID

from django.conf import settings
from django.db.models import Q
from django.http import Http404
from django.middleware.csrf import get_token
from ninja import Field, Query, Router, Schema, Status
from ninja.pagination import paginate
from pydantic import WithJsonSchema

from apps.accounts import services
from apps.accounts.models import RoleGrant, User
from apps.accounts.schemas import ConfigOut, RoleGrantIn, UserOut
from config.errors import DomainError

router = Router()
MEGABYTE = 1024 * 1024
ROLES = {"lab": RoleGrant.Role.LAB, "management": RoleGrant.Role.MANAGEMENT}
# Documents `/roles/lab` and `/roles/management` in the OpenAPI (contracts/api.md). It stays a
# plain string on purpose: someone outside the Laboratório gets 403 before an unknown role's 404.
RoleName = Annotated[str, WithJsonSchema({"type": "string", "enum": list(ROLES)})]


@router.get("/config", response=ConfigOut, auth=None)
def get_config(request):
    get_token(request)  # makes sure the SPA has the CSRF cookie
    return {
        "max_attachments": settings.ATTACHMENT_MAX_COUNT,
        "max_image_pdf_bytes": settings.ATTACHMENT_MAX_MB * MEGABYTE,
        "max_video_bytes": settings.ATTACHMENT_MAX_VIDEO_MB * MEGABYTE,
        "accepted_types": settings.ATTACHMENT_ACCEPTED_TYPES,
        "privacy_contact": settings.PRIVACY_CONTACT,
        "email_retention_days": settings.EMAIL_RETENTION_DAYS,
        "access_refusal_retention_days": settings.ACCESS_REFUSAL_RETENTION_DAYS,
        "ai_provider_notice": settings.AI_PROVIDER_NOTICE,
        "login_provider": settings.OIDC_PROVIDER.upper(),
    }


@router.get("/me", response=UserOut)
def get_me(request):
    return request.user


# --- Roles (FR-004, FR-005) ----------------------------------------------------------------------


def _require_lab(request):
    if not request.user.is_lab:
        raise DomainError(403, "forbidden", "Só o Laboratório de Inovação administra perfis.")


def _role(request, role):
    _require_lab(request)
    if role not in ROLES:
        raise Http404
    return ROLES[role]


def _user(user_id):
    user = User.objects.filter(pk=user_id).first()
    if user is None:
        raise Http404
    return user


class UserSearch(Schema):
    q: str = Field("", max_length=200)


@router.get("/users", response=list[UserOut])
@paginate
def search_users(request, filters: Query[UserSearch]):
    """People who have signed in at least once, by name or login; only active ones (FR-004)."""
    _require_lab(request)
    users = User.objects.filter(is_active=True)
    if q := filters.q.strip():
        users = users.filter(
            Q(full_name__unaccent__icontains=q) | Q(username__unaccent__icontains=q)
        )
    return users.order_by("full_name", "pk")


@router.get("/roles/{role}", response=list[UserOut])
def list_members(request, role: RoleName):
    """Current members, including deactivated ones, so they can be removed (FR-004)."""
    flag = services.FLAGS[_role(request, role)]
    return User.objects.filter(**{flag: True}).order_by("full_name", "pk")


@router.post("/roles/{role}", response={201: UserOut})
def grant(request, role: RoleName, data: RoleGrantIn):
    role = _role(request, role)
    subject = _user(data.user_id)
    services.grant_role(request.user, subject, role)
    subject.refresh_from_db()
    return Status(201, subject)


@router.delete("/roles/{role}/{uuid:user_id}", response={204: None})
def revoke(request, role: RoleName, user_id: UUID):
    role = _role(request, role)
    services.revoke_role(request.user, _user(user_id), role)
    return Status(204, None)
