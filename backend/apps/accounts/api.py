from django.conf import settings
from django.middleware.csrf import get_token
from ninja import Router

from apps.accounts.schemas import ConfigOut, UserOut

router = Router()
MEGABYTE = 1024 * 1024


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
