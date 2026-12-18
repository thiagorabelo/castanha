"""GET /config and GET /me (T018; contracts/api.md)."""

import pytest

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("provider", ["keycloak", "google"])
def test_config_is_public(client, request, settings, provider):
    request.getfixturevalue(provider)
    settings.ATTACHMENT_MAX_COUNT = 5
    settings.ATTACHMENT_MAX_MB = 20
    settings.ATTACHMENT_MAX_VIDEO_MB = 200
    settings.PRIVACY_CONTACT = "encarregado@tre-pi.example"
    settings.EMAIL_RETENTION_DAYS = 90
    settings.ACCESS_REFUSAL_RETENTION_DAYS = 45
    settings.AI_PROVIDER_NOTICE = "Provedor X"
    response = client.get("/api/v1/config")
    assert response.status_code == 200
    assert response.json() == {
        "max_attachments": 5,
        "max_image_pdf_bytes": 20 * 1024 * 1024,
        "max_video_bytes": 200 * 1024 * 1024,
        "accepted_types": [
            "application/pdf",
            "image/jpeg",
            "image/png",
            "image/webp",
            "video/mp4",
            "video/webm",
            "video/quicktime",
        ],
        "privacy_contact": "encarregado@tre-pi.example",
        "email_retention_days": 90,
        "access_refusal_retention_days": 45,
        "ai_provider_notice": "Provedor X",
        "login_provider": provider.upper(),
    }
    assert "csrftoken" in response.cookies


def test_me(lab_client):
    user = lab_client.user
    assert lab_client.get("/api/v1/me").json() == {
        "id": str(user.pk),
        "name": user.full_name,
        "email": user.email,
        "is_lab": True,
        "is_management": False,
        "is_active": True,
    }


def test_me_requires_a_session(client):
    response = client.get("/api/v1/me")
    assert response.status_code == 401
    assert response.json() == {
        "code": "not_authenticated",
        "message": "Sua sessão terminou ou ainda não foi iniciada. Entre de novo.",
    }


def test_openapi_follows_the_session_rule(client, user_client):
    assert client.get("/api/v1/openapi.json").status_code == 401
    paths = user_client.get("/api/v1/openapi.json").json()["paths"]
    assert {"/api/v1/config", "/api/v1/me"} <= paths.keys()


def test_api_responses_are_not_cached(client):
    assert "no-store" in client.get("/api/v1/config")["Cache-Control"]
