"""OIDC login with the TRE-PI Keycloak, the only provider (research R2, ADR 0007).

Nothing in this module logs claims.
"""

import jwt
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, models, transaction
from mozilla_django_oidc.auth import OIDCAuthenticationBackend

from apps.accounts.models import AccessRefusal, EmailChange, RoleGrant, User
from apps.accounts.services import grant_lab_if_leaderless


class Reason(models.TextChoices):
    """`motivo` of /acesso-recusado (contracts/api.md)."""

    DOMAIN = "dominio"
    REGISTERED = "cadastro"
    INACTIVE = "desativado"
    FAILURE = "falha"


class LoginRefused(Exception):
    def __init__(self, reason):
        super().__init__(reason.value)
        self.reason = reason


def callback_url():
    # From the configuration, not from the Host header, which depends on the proxies in front.
    return f"{settings.APP_BASE_URL}/oidc/callback/"


def is_taken_by_another(sub, email, username):
    return (
        User.objects.exclude(oidc_sub=sub)
        .filter(models.Q(email__iexact=email) | models.Q(username=username))
        .exists()
    )


def _institutional_email(claims):
    """Checks the account in the order of research R2 and returns its lowercase e-mail."""
    email = claims.get("email")
    email = email.strip().lower() if isinstance(email, str) else ""
    try:
        validate_email(email)
    except ValidationError:
        raise LoginRefused(Reason.FAILURE) from None

    # `email_verified` is not demanded: the accounts come from the TRE-PI's own records (FR-001).
    if email.rpartition("@")[2] not in settings.OIDC_ALLOWED_DOMAINS:
        AccessRefusal.objects.create(email=email)
        raise LoginRefused(Reason.DOMAIN)
    return email


def _create_user(**fields):
    user = User.objects.create_user(
        is_lab=fields["email"] in settings.LAB_INITIAL_MEMBERS, **fields
    )
    if user.is_lab:
        RoleGrant.objects.create(
            subject=user, role=RoleGrant.Role.LAB, action=RoleGrant.Action.GRANT, actor=None
        )
    return user


def sign_in(claims):
    """Returns the active user of these validated claims, created or updated, or refuses.

    Only `sub`, login, name and e-mail are read (FR-002); CPF, `vinculoTre` and any other claim
    are ignored (FR-111).
    """
    email = _institutional_email(claims)
    sub = claims["sub"]
    profile = {
        "username": claims.get("preferred_username") or email,
        "full_name": (claims.get("name") or email.partition("@")[0])[:255],
        "email": email,
    }
    if is_taken_by_another(sub, email, profile["username"]):
        raise LoginRefused(Reason.REGISTERED)

    user = User.objects.filter(oidc_sub=sub).first()
    try:
        with transaction.atomic():
            if user is None:
                return _create_user(oidc_sub=sub, **profile)
            if user.is_active:
                grant_lab_if_leaderless(user, email)
                if user.email.lower() != email:  # a change of case only is not recorded (FR-102)
                    EmailChange.objects.create(user=user)
                for field, value in profile.items():
                    setattr(user, field, value)
                user.save(update_fields=profile.keys())
    except IntegrityError:
        # Someone else was faster. If it was this same person (two tabs), the login goes on.
        user = User.objects.filter(oidc_sub=sub, email=email).first()
        if user is None:
            raise LoginRefused(Reason.REGISTERED) from None
    if not user.is_active:
        raise LoginRefused(Reason.INACTIVE)
    return user


def keep_id_token(request):
    """Stores the ID token of this login in the session, for the logout (FR-009).

    Call it after `auth.login()`, which empties the session when someone else was signed in.
    """
    backend = InstitutionalAccountBackend()
    backend.request = request
    backend.store_tokens(None, request.oidc_id_token)


class InstitutionalAccountBackend(OIDCAuthenticationBackend):
    """Uses the library for the protocol and replaces how people are recognised."""

    def authenticate(self, request, nonce=None, code_verifier=None, **kwargs):
        if request is None or nonce is None:
            return None
        payload = {
            "client_id": self.OIDC_RP_CLIENT_ID,
            "client_secret": self.OIDC_RP_CLIENT_SECRET,
            "grant_type": "authorization_code",
            "code": request.GET["code"],
            "redirect_uri": callback_url(),
            "code_verifier": code_verifier,
        }
        # Claims come only from the validated ID token.
        id_token = self.get_token(payload)["id_token"]
        user = sign_in(self.verify_token(id_token, nonce=nonce))
        request.oidc_id_token = id_token  # for `keep_id_token`, once the session is the person's
        return user

    def get_payload_data(self, token, key):
        """The library checks only the signature; `iss`, `aud` and the mandatory claims go here."""
        return jwt.decode(
            token,
            key,
            algorithms=[self.OIDC_RP_SIGN_ALGO],
            audience=self.OIDC_RP_CLIENT_ID,
            issuer=settings.OIDC_ISSUER,
            leeway=30,
            options={"require": ["iss", "aud", "exp", "iat", "sub"]},
        )

    def get_user(self, user_id):
        """Runs on every request: a deactivated person loses access right away (FR-009)."""
        return User.objects.filter(pk=user_id, is_active=True).first()
