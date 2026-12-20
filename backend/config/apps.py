from django.contrib.admin.apps import AdminConfig


class EmergencyAdminConfig(AdminConfig):
    """Replaces the default admin site, which asks for a password (research R11)."""

    default_site = "config.admin_site.EmergencyAdminSite"
