"""Users and their audit records in the emergency panel (FR-007, FR-102, FR-107, FR-110).

The fields that identify a person are read-only: if the e-mail could be edited, whoever is in the
panel could grant it to someone else. They change only through the two actions below.
"""

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin import helpers
from django.template.response import TemplateResponse

from apps.accounts import services
from apps.accounts.models import AccessRefusal, EmailChange, RoleGrant, User

Role = RoleGrant.Role
ERASE = "Eliminar dados pessoais"
RELEASE = "Liberar e-mail"


class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["is_lab", "is_management", "is_active"]

    def clean(self):
        """The rules of the roles service, shown as form errors (FR-004, FR-005)."""
        data = super().clean()
        stored = self.instance
        granting = (data.get("is_lab") and not stored.is_lab) or (
            data.get("is_management") and not stored.is_management
        )
        if granting and not data.get("is_active"):
            raise forms.ValidationError("Uma pessoa desativada não pode receber perfis.")
        removing_lab = stored.is_lab and not data.get("is_lab")
        if (
            removing_lab
            and stored.is_active
            and not User.objects.filter(is_lab=True, is_active=True).exclude(pk=stored.pk).exists()
        ):
            raise forms.ValidationError(
                "O Laboratório de Inovação precisa de pelo menos um membro ativo. "
                "Inclua outra pessoa antes de retirar este perfil."
            )
        return data


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    form = UserForm
    list_display = ["full_name", "email", "username", "is_lab", "is_management", "is_active"]
    list_filter = ["is_active", "is_lab", "is_management"]
    search_fields = ["full_name", "email", "username"]
    ordering = ["full_name", "pk"]
    fields = [
        "full_name",
        "email",
        "username",
        "oidc_sub",
        "date_joined",
        "is_active",
        "is_lab",
        "is_management",
    ]
    readonly_fields = ["full_name", "email", "username", "oidc_sub", "date_joined"]
    actions = ["erase_personal_data", "release_email"]

    def has_add_permission(self, request):
        return False  # people come only from the institutional login (FR-002)

    def has_delete_permission(self, request, obj=None):
        return False  # it would delete their records in cascade (research R11)

    def save_model(self, request, obj, form, change):
        """`is_active` goes straight; the roles go through the roles service, with a record.

        Deactivating also ends the person's sessions at once (FR-111).
        """
        stored = User.objects.get(pk=obj.pk)
        wanted = {Role.LAB: obj.is_lab, Role.MANAGEMENT: obj.is_management}
        obj.is_lab, obj.is_management = stored.is_lab, stored.is_management
        obj.save(update_fields=["is_active"])
        if stored.is_active and not obj.is_active:
            services.end_sessions(obj)
        services.set_roles_from_panel(request.user, obj, wanted)
        obj.refresh_from_db()

    # --- Actions (FR-102, FR-110) ------------------------------------------------------------

    @admin.action(description=ERASE, permissions=["change"])
    def erase_personal_data(self, request, queryset):
        users = list(queryset.order_by("full_name", "pk"))
        if request.POST.get("post") != "yes":
            return self._confirmation(
                request,
                users,
                action="erase_personal_data",
                title=ERASE,
                template="erase_personal_data.html",
                warnings=self._last_member_warning(users),
            )
        for user in users:
            services.erase_personal_data(request.user, user)
            self.log_change(request, user, f"Ação: {ERASE}.")
        self.message_user(
            request, f"Dados pessoais eliminados de {len(users)} cadastro(s).", messages.SUCCESS
        )
        return None

    @admin.action(description=RELEASE, permissions=["change"])
    def release_email(self, request, queryset):
        users = list(queryset.order_by("full_name", "pk"))
        if request.POST.get("post") != "yes":
            return self._confirmation(
                request,
                users,
                action="release_email",
                title=RELEASE,
                template="release_email.html",
                warnings=self._list_warnings(users) + self._last_member_warning(users),
            )
        for user in users:
            services.release_email(user)
            self.log_change(request, user, f"Ação: {RELEASE}.")
        self.message_user(
            request, f"E-mail liberado em {len(users)} cadastro(s).", messages.SUCCESS
        )
        return None

    def _confirmation(self, request, users, *, action, title, template, warnings):
        context = {
            **self.admin_site.each_context(request),
            "title": f"{title}: confirmação",
            "opts": self.model._meta,
            "users": users,
            "action": action,
            "action_label": title,
            "action_checkbox_name": helpers.ACTION_CHECKBOX_NAME,
            "warnings": warnings,
        }
        return TemplateResponse(request, f"admin/accounts/user/{template}", context)

    @staticmethod
    def _last_member_warning(users):
        if services.leaves_lab_without_active_member(users):
            return [
                "Esta ação atinge o último membro ativo do Laboratório de Inovação. Depois "
                "dela, o Laboratório fica sem ninguém para administrar perfis e curadoria: "
                "inclua outra pessoa no perfil Laboratório por este painel (FR-005)."
            ]
        return []

    @staticmethod
    def _list_warnings(users):
        lists = {
            "LAB_INITIAL_MEMBERS": settings.LAB_INITIAL_MEMBERS,
            "EMERGENCY_ADMIN_USERS": settings.EMERGENCY_ADMIN_USERS,
        }
        return [
            f"O e-mail {user.email} está na lista {name}. Se ele passou a outra pessoa, "
            "retire-o da configuração antes de liberar; senão, ela herda esse acesso ao entrar."
            for user in users
            for name, emails in lists.items()
            if user.email.lower() in emails
        ]


@admin.register(RoleGrant)
class RoleGrantAdmin(admin.ModelAdmin):
    """Read-only: it also decides the votes of former Laboratório members (research R12)."""

    list_display = ["created_at", "subject_name", "role", "action", "actor_name"]
    list_filter = ["role", "action"]
    list_select_related = ["subject", "actor"]
    fields = ["subject", "role", "action", "actor", "created_at"]
    readonly_fields = fields

    @admin.display(description="pessoa")
    def subject_name(self, obj):
        return obj.subject.full_name

    @admin.display(description="feito por")
    def actor_name(self, obj):
        return obj.actor.full_name if obj.actor else "Sistema"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AccessRefusal)
class AccessRefusalAdmin(admin.ModelAdmin):
    """Visible only here; deleted on request of the person (FR-102) or after the period (FR-107)."""

    list_display = ["created_at", "email"]
    search_fields = ["email"]
    date_hierarchy = "created_at"
    fields = ["email", "created_at"]
    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(EmailChange)
class EmailChangeAdmin(admin.ModelAdmin):
    """Read-only audit record (FR-102, FR-103): who signed in with another e-mail, and when.

    It keeps neither e-mail; IT checks the account in Keycloak.
    """

    list_display = ["created_at", "user_name"]
    list_select_related = ["user"]
    date_hierarchy = "created_at"
    fields = ["user", "created_at"]
    readonly_fields = fields

    @admin.display(description="pessoa")
    def user_name(self, obj):
        return obj.user.full_name

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
