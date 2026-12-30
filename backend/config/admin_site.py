"""The admin of the Laboratório (FR-301, FR-305, research R301).

Who enters is computed on every request from the role and `is_active`. The login is only the
institutional one, and leaving goes through /sair, as in the rest of the system (FR-009).
"""

from functools import update_wrapper
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST

from apps.accounts.policies import can_use_admin


class CastanhaAdminSite(admin.AdminSite):
    site_header = "Admin"
    site_title = "Admin — Castanha"
    index_title = "Dados do catálogo"
    enable_nav_sidebar = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.register(LogEntry, LogEntryAdmin)

    def each_context(self, request):
        """The link to the catalog is absolute: the admin may be open on the backend itself."""
        return super().each_context(request) | {"site_url": f"{settings.APP_BASE_URL}/ideias"}

    def has_permission(self, request):
        user = request.user
        return user.is_authenticated and can_use_admin(user)

    def admin_view(self, view, cacheable=False):
        """Someone signed in without access gets 403 instead of a login form."""
        wrapped = super().admin_view(view, cacheable)

        def inner(request, *args, **kwargs):
            if request.user.is_authenticated and not self.has_permission(request):
                raise PermissionDenied
            return wrapped(request, *args, **kwargs)

        return update_wrapper(inner, view)

    def login(self, request, extra_context=None):
        """No password form: the institutional login, then back to where the person was."""
        if request.user.is_authenticated:
            if self.has_permission(request):
                return HttpResponseRedirect(self._next(request))
            raise PermissionDenied
        query = urlencode({"next": self._next(request)})
        return HttpResponseRedirect(f"{settings.LOGIN_URL}?{query}")

    def _next(self, request):
        target = request.GET.get("next", "")
        if url_has_allowed_host_and_scheme(target, allowed_hosts=None) and target.startswith(
            "/admin/"
        ):
            return target
        return "/admin/"

    def logout(self, request, extra_context=None):
        return _logout(request)

    def password_change(self, request, extra_context=None):
        raise Http404

    def password_change_done(self, request, extra_context=None):
        raise Http404


@require_POST
@csrf_protect
@never_cache
def _logout(request):
    """Leads to the confirmation of the SPA, which ends the session (FR-009).

    The address is absolute because the admin may be open on the backend itself, without the SPA.
    """
    return HttpResponseRedirect(f"{settings.APP_BASE_URL}/sair")


class LogEntryAdmin(admin.ModelAdmin):
    """The change log of the admin: read-only and permanent (FR-103, FR-305)."""

    list_display = ["action_time", "user", "content_type", "object_id", "action_flag"]
    list_filter = ["action_flag", "content_type"]
    date_hierarchy = "action_time"
    fields = [
        "action_time",
        "user",
        "content_type",
        "object_id",
        "object_repr",
        "action_flag",
        "change_message",
    ]
    readonly_fields = fields
    list_select_related = ["user", "content_type"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
