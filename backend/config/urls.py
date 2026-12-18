"""Routes served by Django; everything else belongs to the SPA (infra/nginx/default.conf).

`/admin/` is added together with its own AdminSite (T140): the default one asks for a password.
"""

from django.urls import path, re_path

from apps.accounts import views
from config.api import api, api_not_found

urlpatterns = [
    path("api/v1/", api.urls),
    re_path(r"^api/", api_not_found),
    path("oidc/authenticate/", views.LoginView.as_view(), name="oidc_authentication_init"),
    path("oidc/callback/", views.CallbackView.as_view(), name="oidc_authentication_callback"),
    path("oidc/logout/", views.LogoutView.as_view(), name="oidc_logout"),
]
