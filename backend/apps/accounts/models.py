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
    oidc_sub = models.CharField(
        verbose_name="identificador no serviço de login", max_length=255, unique=True
    )
    username = models.CharField(verbose_name="login", max_length=254, unique=True)
    full_name = models.CharField(verbose_name="nome", max_length=255)
    email = models.EmailField(verbose_name="e-mail", max_length=254)
    is_lab = models.BooleanField(verbose_name="Laboratório", default=False)
    is_management = models.BooleanField(verbose_name="Gestão", default=False)
    is_active = models.BooleanField(verbose_name="ativo", default=True)
    date_joined = models.DateTimeField(verbose_name="cadastrado em", auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "username"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["oidc_sub", "full_name", "email"]

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"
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
    subject = models.ForeignKey(
        User, models.PROTECT, related_name="role_grants", verbose_name="pessoa"
    )
    role = models.CharField(verbose_name="perfil", max_length=10, choices=Role)
    action = models.CharField(verbose_name="ação", max_length=6, choices=Action)
    # Null means the system (initial members of the Laboratório).
    actor = models.ForeignKey(
        User, models.PROTECT, null=True, related_name="role_grants_made", verbose_name="feito por"
    )
    created_at = models.DateTimeField(verbose_name="data", auto_now_add=True)

    class Meta:
        verbose_name = "registro de perfil"
        verbose_name_plural = "registros de perfis"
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
    email = models.EmailField(verbose_name="e-mail recusado", max_length=254)
    created_at = models.DateTimeField(verbose_name="data", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "recusa de acesso"
        verbose_name_plural = "recusas de acesso"

    def __str__(self):
        return f"AccessRefusal {self.pk}"


class EmailChange(models.Model):
    """A user signed in with an e-mail other than the stored one (FR-102, FR-103).

    Neither e-mail is kept: who and when are enough for IT to check it in Keycloak.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User, verbose_name="pessoa", on_delete=models.PROTECT, related_name="email_changes"
    )
    created_at = models.DateTimeField(verbose_name="data", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "troca de e-mail"
        verbose_name_plural = "trocas de e-mail"

    def __str__(self):
        return f"EmailChange {self.pk}"
