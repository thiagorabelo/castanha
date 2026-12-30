def can_use_admin(user):
    """The Django admin is for active Laboratório members (FR-301): computed, never stored.

    The API never asks this: it follows the roles, whatever the admin allows.
    """
    return bool(user.is_active and user.is_lab)
