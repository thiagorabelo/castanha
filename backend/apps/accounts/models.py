import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower

from apps.accounts.policies import has_emergency_access


class UserManager(BaseUserManager):
    def create_user(self, **fields):
        user = self.model(**fields)
        user.set_unusable_password()
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    """Someone who has signed in with the institutional account at least once (FR-002)."""

    last_login = None  # not needed, so not collected

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    oidc_sub = models.CharField(max_length=255, unique=True)
    username = models.CharField(max_length=254, unique=True)
    full_name = models.CharField(max_length=255)
    email = models.EmailField(max_length=254)
    is_lab = models.BooleanField(default=False)
    is_management = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "username"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["oidc_sub", "full_name", "email"]

    class Meta:
        constraints = [models.UniqueConstraint(Lower("email"), name="user_email_unique")]

    def __str__(self):
        # Type and id only: the admin log copies it into a permanent record (data-model.md).
        return f"User {self.pk}"

    # The emergency panel is the only use of Django permissions (research R11).

    @property
    def is_staff(self):
        return has_emergency_access(self)

    def has_perm(self, perm, obj=None):
        return has_emergency_access(self)

    def has_module_perms(self, app_label):
        return has_emergency_access(self)


class RoleGrant(models.Model):
    """Permanent record of role grants and revocations (FR-004, FR-005, FR-006)."""

    class Role(models.TextChoices):
        LAB = "LAB", "Laboratório de Inovação"
        MANAGEMENT = "MANAGEMENT", "Gestão"

    class Action(models.TextChoices):
        GRANT = "GRANT", "Concessão"
        REVOKE = "REVOKE", "Revogação"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subject = models.ForeignKey(User, models.PROTECT, related_name="role_grants")
    role = models.CharField(max_length=10, choices=Role)
    action = models.CharField(max_length=6, choices=Action)
    # Null means the system (initial members of the Laboratório).
    actor = models.ForeignKey(User, models.PROTECT, null=True, related_name="role_grants_made")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["subject", "role", "action", "-created_at"], name="rolegrant_latest"
            ),
        ]

    def __str__(self):
        return f"RoleGrant {self.pk}"


class AccessRefusal(models.Model):
    """An account from outside the institutional domains tried to sign in (FR-107)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(max_length=254)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return f"AccessRefusal {self.pk}"
