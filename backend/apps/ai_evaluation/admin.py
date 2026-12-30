"""The evaluations and the prompt of the AI in the admin (contracts/admin.md of spec 003)."""

from django import forms
from django.contrib import admin, messages
from django.contrib.admin.options import ActionLocation
from django.contrib.admin.widgets import AdminTextareaWidget
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils.safestring import mark_safe

from apps.ai_evaluation import services
from apps.ai_evaluation.models import AIEvaluation, PromptVersion
from apps.ai_evaluation.prompts import FIXED_PROMPT
from config.errors import DomainError


@admin.register(AIEvaluation)
class AIEvaluationAdmin(admin.ModelAdmin):
    """The suggestions may repeat personal data of the idea, so they can be edited (FR-089)."""

    list_display = [
        "idea",
        "status",
        "prompt_version",
        "evaluated_version",
        "requested_at",
        "completed_at",
    ]
    list_filter = ["status"]
    list_select_related = ["idea", "prompt_version"]
    empty_value_display = "—"  # no version: it never started, or the version was deleted
    raw_id_fields = ["idea"]
    fields = [
        "idea",
        "status",
        "evaluated_version",
        "cost_score",
        "feasibility_score",
        "execution_score",
        "suggestions",
        "skipped_attachments",
        "model_name",
        "prompt_version",
        "failure_reason",
        "attempts",
        "timeout_cycles",
        "queued_at",
        "requested_at",
        "started_at",
        "completed_at",
    ]
    readonly_fields = [
        name
        for name in fields
        if name
        not in {"status", "cost_score", "feasibility_score", "execution_score", "suggestions"}
    ]

    def has_add_permission(self, request):
        return False


REMINDERS = mark_safe(  # noqa: S308 - fixed text
    "<ul>"
    "<li>O texto vai ao serviço de IA em cada avaliação.</li>"
    "<li>O texto não pode conter dados de pessoas.</li>"
    "<li>Teste o texto fora da produção antes de salvá-lo aqui.</li>"
    "</ul>"
)
TEXT_HELP = (
    "Aceita a sintaxe Markdown: # para título, **negrito**, *itálico*, > para citação, "
    "- para lista e 1. para lista numerada. O limite é 10.000 caracteres."
)
EDITOR = "admin/ai_evaluation"  # static files; their origin is in VENDOR.md


class PromptVersionForm(forms.ModelForm):
    """Saving creates another version. The server checks everything: the editor hides the field,
    so the browser could not show why it refused the form (research R308).
    """

    text = forms.CharField(
        label="Texto do prompt",
        help_text=TEXT_HELP,
        required=False,
        strip=False,
        widget=AdminTextareaWidget,
    )
    # The active version when the page was opened (R310). Any other value is a conflict, not an
    # error of this field, so it is never converted to a number.
    base = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = PromptVersion
        fields = ["text"]

    class Media:
        css = {
            "all": [
                f"{EDITOR}/css/fontawesome.min.css",
                f"{EDITOR}/css/solid.min.css",
                f"{EDITOR}/easymde.min.css",
                f"{EDITOR}/prompt-editor.css",
            ]
        }
        js = [f"{EDITOR}/easymde.min.js", f"{EDITOR}/prompt-editor.js"]

    def clean_text(self):
        try:
            return services.clean_prompt_text(self.cleaned_data["text"])
        except DomainError as error:
            raise forms.ValidationError(error.message) from error

    def clean(self):
        """The lock lasts until the version is saved: the admin saves in one transaction."""
        data = super().clean()
        if "text" not in data:
            return data
        services.lock_prompt_versions()
        active = PromptVersion.objects.get(is_active=True)
        if data.get("base") != str(active.number):
            self.data = self.data.copy()
            self.data[self.add_prefix("base")] = str(active.number)
            raise forms.ValidationError(
                f"A versão ativa mudou para a nº {active.number} enquanto você editava. Confira "
                "essa versão. Se quiser substituí-la pelo seu texto, salve de novo."
            )
        if data["text"] == active.text:
            raise forms.ValidationError(
                f"O texto é igual ao da versão ativa (nº {active.number}). "
                "Nenhuma versão foi criada."
            )
        return data


@admin.register(PromptVersion)
class PromptVersionAdmin(admin.ModelAdmin):
    """Adding is editing the prompt; a saved version never changes (research R309)."""

    list_display = ["number", "author_name", "created_at", "is_active"]
    list_select_related = ["author"]
    ordering = ["-number"]
    actions = ["reactivate"]
    fields = ["number", "author_name", "created_at", "is_active", "text"]
    readonly_fields = ["fixed_part", "author_name"]

    @admin.display(description="autor", ordering="author__full_name")
    def author_name(self, obj):
        return obj.author.full_name if obj.author else "Sistema"

    @admin.display(description="Texto enviado")
    def fixed_part(self, obj):
        return FIXED_PROMPT

    # --- Edit --------------------------------------------------------------------------------

    def get_fieldsets(self, request, obj=None):
        if obj is not None:
            return super().get_fieldsets(request, obj)
        return [
            (None, {"description": REMINDERS, "fields": ["text", "base"]}),
            (
                "Parte fixa (não editável)",
                {
                    "description": "É enviada sempre, depois do texto acima.",
                    "fields": ["fixed_part"],
                },
            ),
        ]

    def get_form(self, request, obj=None, change=False, **kwargs):
        if obj is None:
            kwargs["form"] = PromptVersionForm
        return super().get_form(request, obj, change=change, **kwargs)

    def get_changeform_initial_data(self, request):
        """Always the active version, never what the address says."""
        active = PromptVersion.objects.get(is_active=True)
        return {"text": active.text, "base": active.number}

    def add_view(self, request, form_url="", extra_context=None):
        return super().add_view(
            request,
            form_url,
            {
                "title": "Editar o prompt da IA",
                "show_save_and_add_another": False,
                "show_save_and_continue": False,
                **(extra_context or {}),
            },
        )

    def save_model(self, request, obj, form, change):
        obj.number = services.create_prompt_version(request.user, obj.text).number
        obj.refresh_from_db()

    def has_change_permission(self, request, obj=None):
        return False

    # --- Reactivate --------------------------------------------------------------------------

    @admin.action(description="Reativar versão", permissions=["add"])
    def reactivate(self, request, queryset):
        chosen = list(queryset[:2])
        if len(chosen) != 1:
            self.message_user(
                request, "Marque só uma versão para reativar. Nada mudou.", messages.WARNING
            )
            return
        [version] = chosen
        with transaction.atomic():
            changed = services.reactivate_prompt_version(version)
            if changed:
                self.log_change(request, version, "Versão reativada.")
        if changed:
            self.message_user(
                request, f"A versão nº {version.number} é a ativa agora.", messages.SUCCESS
            )
        else:
            self.message_user(
                request, f"A versão nº {version.number} já é a ativa. Nada mudou.", messages.INFO
            )

    # --- Delete, one at a time (FR-328) ------------------------------------------------------

    def get_actions(self, request, action_location=ActionLocation.CHANGE_LIST):
        actions = super().get_actions(request, action_location=action_location)
        actions.pop("delete_selected", None)
        return actions

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and (obj is None or obj.is_deletable)

    def delete_model(self, request, obj):
        try:
            services.delete_prompt_version(obj)
        except DomainError as error:  # it became the active one after the page was checked
            raise PermissionDenied from error

    def delete_view(self, request, object_id, extra_context=None):
        """The database may refuse only at the end of the transaction, which is in the parent."""
        try:
            return super().delete_view(request, object_id, extra_context)
        except IntegrityError:
            self.message_user(
                request,
                "Uma avaliação começou a usar esta versão agora. Tente excluir de novo.",
                messages.ERROR,
            )
            return self._to_the_list()

    def response_delete(self, request, obj_display, obj_id):
        """Without the change permission, Django would lead to the index of the admin."""
        super().response_delete(request, obj_display, obj_id)
        return self._to_the_list()

    @staticmethod
    def _to_the_list():
        return HttpResponseRedirect(reverse("admin:ai_evaluation_promptversion_changelist"))
