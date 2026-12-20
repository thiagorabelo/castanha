from django.conf import settings


def has_emergency_access(user):
    """Emergency panel (FR-007): computed from the configuration, never stored.

    It does not depend on the roles and grants nothing in the API.
    """
    return bool(user.is_active and user.email.lower() in settings.EMERGENCY_ADMIN_USERS)
