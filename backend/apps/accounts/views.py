"""Login and logout, outside the API (contracts/api.md, "Login e saída")."""

import logging
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import auth
from django.http import HttpResponseRedirect
from django.utils import timezone
from mozilla_django_oidc.views import (
    OIDCAuthenticationCallbackView,
    OIDCAuthenticationRequestView,
    OIDCLogoutView,
)

from apps.accounts.oidc import SWITCH_ACCOUNT_PROMPT, LoginRefused, Reason, callback_url

logger = logging.getLogger(__name__)


class LoginView(OIDCAuthenticationRequestView):
    def get_extra_params(self, request):
        params = {"redirect_uri": callback_url()}
        if request.GET.get("trocar_conta") == "1":
            params["prompt"] = SWITCH_ACCOUNT_PROMPT[settings.OIDC_PROVIDER]
        return params


class CallbackView(OIDCAuthenticationCallbackView):
    def get(self, request):
        # An error answer never reaches the library, which would close a session already open.
        if request.GET.get("error"):
            request.session.get("oidc_states", {}).pop(request.GET.get("state"), None)
            request.session.modified = True
            return self.login_failure()
        try:
            return super().get(request)
        except LoginRefused as refusal:
            return self.login_failure(refusal.reason)
        except Exception as exc:  # provider down, invalid token, unknown state... (FR-109)
            logger.warning("login failed: %s", exc)
            return self.login_failure()

    def login_success(self):
        destination = self.success_url  # read first: login() may clear the session
        auth.login(self.request, self.user)
        self.request.session.pop("oidc_login_next", None)
        # A fixed date, which use does not extend (FR-009).
        self.request.session.set_expiry(
            timezone.now() + timedelta(hours=settings.SESSION_MAX_HOURS)
        )
        return HttpResponseRedirect(destination)

    def login_failure(self, reason=Reason.FAILURE):
        return HttpResponseRedirect(f"/acesso-recusado?{urlencode({'motivo': reason.value})}")


class LogoutView(OIDCLogoutView):
    """Closes only the catalog session; the institutional account stays open."""

    http_method_names = ["post"]
    redirect_url = "/saida"
