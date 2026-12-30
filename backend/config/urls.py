"""Routes served by Django; everything else belongs to the SPA (infra/nginx/default.conf).

`/admin/` is the admin of the Laboratório, with its own AdminSite (config/admin_site.py).
"""

from django.contrib import admin
from django.urls import path, re_path

from apps.accounts import views
from config.api import api, api_not_found

urlpatterns = [
    path("api/v1/", api.urls),
    re_path(r"^api/", api_not_found),
    path("oidc/authenticate/", views.LoginView.as_view(), name="oidc_authentication_init"),
    path("oidc/callback/", views.CallbackView.as_view(), name="oidc_authentication_callback"),
    path("oidc/logout/", views.LogoutView.as_view(), name="oidc_logout"),
    path("admin/", admin.site.urls),
]
