"""The prompt of the AI in the admin (contracts/admin.md, "Prompt da IA").

FR-313, FR-315, FR-317, FR-320 to FR-322, FR-328, research R304, R309 and R310.
"""

import json

import pytest
from django.contrib.admin.models import ADDITION, CHANGE, DELETION
from django.contrib.messages import get_messages
from django.core import mail
from django.db import IntegrityError

from apps.ai_evaluation import services
from apps.ai_evaluation.models import PromptVersion
from apps.ai_evaluation.prompts import FIXED_PROMPT
from apps.notifications.models import Notification
from tests.factories import AIEvaluationFactory, UserFactory
from tests.support.admin import admin_url, bulk, entries, form_data
from tests.support.prompts import initial_text

pytestmark = pytest.mark.django_db

ADD = admin_url(PromptVersion, "add")
LIST = admin_url(PromptVersion, "changelist")


def rows():
    return {row["number"]: row for row in PromptVersion.objects.values()}


def active():
    return PromptVersion.objects.get(is_active=True)


def first():
    return PromptVersion.objects.get(pk=PromptVersion.FIRST)


def create(text, author=None):
    return services.create_prompt_version(author or UserFactory(lab=True), text)


def open_editor(client):
    """What the browser would send back from the page, as it was when opened."""
    return form_data(client.get(ADD))


def save(client, data, text):
    return client.post(ADD, data | {"text": text})


def conflict(number):
    return (
        f"A versão ativa mudou para a nº {number} enquanto você editava. Confira essa versão. "
        "Se quiser substituí-la pelo seu texto, salve de novo."
    )


def assert_refused(response, message, text):
    """The message is on the page, with what the person typed."""
    assert response.status_code == 200
    form = response.context["adminform"].form
    assert [error for errors in form.errors.values() for error in errors] == [message]
    assert form["text"].value() == text
    assert not entries()


def messages_of(response):
    return [str(message) for message in get_messages(response.wsgi_request)]


# --- The editing page ----------------------------------------------------------------------------


def test_the_page_opens_with_the_active_text(lab_client):
    create("Texto ativo")
    response = lab_client.get(ADD)
    assert response.status_code == 200
    assert response.context["title"] == "Editar o prompt da IA"
    form = response.context["adminform"].form
    assert form["text"].value() == "Texto ativo"
    assert form["text"].label == "Texto do prompt"
    assert "Markdown" in form["text"].help_text
    assert "10.000 caracteres" in form["text"].help_text


def test_the_address_does_not_choose_the_text(lab_client):
    """The admin fills forms from the address; a link could bring someone else's text."""
    form = lab_client.get(f"{ADD}?text=Outro&base=99").context["adminform"].form
    assert form["text"].value() == initial_text()
    assert str(form["base"].value()) == "1"


def test_the_page_shows_the_reminders_the_text_and_the_fixed_part_in_order(lab_client):
    page = lab_client.get(ADD).content.decode()
    fixed = FIXED_PROMPT.split("\n\n")
    parts = [
        "serviço de IA",
        "dados de pessoas",
        "fora da produção",
        'name="text"',
        "Parte fixa (não editável)",
        "sempre",
        fixed[0],
        fixed[1],
        'type="submit" value="Salvar"',
    ]
    positions = [page.find(part, page.index('id="promptversion_form"')) for part in parts]
    assert -1 not in positions, dict(zip(parts, positions, strict=True))
    assert positions == sorted(positions)


def test_the_fixed_part_cannot_be_edited(lab_client):
    response = lab_client.get(ADD)
    assert set(response.context["adminform"].form.fields) == {"text", "base"}
    save(lab_client, form_data(response) | {"fixed_part": "Outra parte"}, "Texto novo")
    assert "Outra parte" not in active().text


def test_there_is_a_single_submit_button(lab_client):
    page = lab_client.get(ADD).content.decode()
    form = page[page.index('id="promptversion_form"') :]
    assert form.count('type="submit"') == 1


def test_the_browser_does_not_validate_the_field(lab_client):
    """The editor hides it, so the browser would refuse the form without showing why (R308)."""
    page = lab_client.get(ADD).content.decode()
    start = page.index("<textarea")
    field = page[start : page.index(">", start)]
    assert "required" not in field
    assert "maxlength" not in field


def test_only_the_lab(outsider_client):
    url = admin_url(first(), "change")
    for address in (LIST, ADD, url, admin_url(first(), "delete")):
        assert outsider_client.get(address).status_code == 403
        assert outsider_client.post(address, {"text": "x", "base": "1"}).status_code == 403
    assert list(rows()) == [1]


@pytest.fixture(params=["user_client", "management_client"])
def outsider_client(request):
    return request.getfixturevalue(request.param)


# --- Saving --------------------------------------------------------------------------------------


def test_saving_creates_the_active_version(lab_client):
    before = rows()
    response = save(lab_client, open_editor(lab_client), " Texto\r\nnovo \r\n")
    assert response.status_code == 302
    assert response["Location"] == LIST
    version = active()
    assert version.number > 1
    assert (version.text, version.author) == ("Texto\nnovo", lab_client.user)
    assert rows()[1] == before[1] | {"is_active": False}
    assert not Notification.objects.exists()
    assert not mail.outbox


def test_the_limit_counts_a_line_break_once_and_ignores_the_ends(lab_client):
    text = "a\r\n" * 4_999 + "ab"
    assert save(lab_client, open_editor(lab_client), f"  {text}\r\n").status_code == 302
    assert len(active().text) == 10_000


def test_the_text_of_an_old_version_is_accepted(lab_client):
    create("Segundo texto")
    assert save(lab_client, open_editor(lab_client), initial_text()).status_code == 302
    assert active().number > 2
    assert active().text == initial_text()


EMPTY = "Escreva o texto do prompt."
TOO_LONG = "O texto tem 10.001 caracteres. O limite é 10.000."


@pytest.mark.parametrize(
    ("text", "message"), [("", EMPTY), (" \r\n\t ", EMPTY), ("x" * 10_001, TOO_LONG)]
)
@pytest.mark.parametrize("stale", [False, True])
def test_the_rules_of_the_text_come_first(lab_client, text, message, stale):
    data = open_editor(lab_client)
    if stale:
        create("Segundo texto")
    before = rows()
    assert_refused(save(lab_client, data, text), message, text)
    assert rows() == before


@pytest.mark.parametrize("ends", ["{}", " {}\r\n"])
def test_the_same_text_creates_nothing(lab_client, ends):
    version = create("Um\nDois")
    before = rows()
    text = ends.format("Um\r\nDois")
    response = save(lab_client, open_editor(lab_client), text)
    message = (
        f"O texto é igual ao da versão ativa (nº {version.number}). Nenhuma versão foi criada."
    )
    assert_refused(response, message, text)
    assert rows() == before


# --- Two people editing (FR-321, R310) -----------------------------------------------------------


def _new_text():
    return create("Texto de outra pessoa")


def _reactivation():
    services.reactivate_prompt_version(first())
    return first()


@pytest.mark.parametrize("other_change", [_new_text, _reactivation])
def test_a_change_in_between_is_not_overwritten_without_a_warning(lab_client, other_change):
    create("Segundo texto")
    data = open_editor(lab_client)
    other = other_change()
    before = rows()

    response = save(lab_client, data, "Meu texto")
    assert_refused(response, conflict(other.number), "Meu texto")
    assert rows() == before

    # Saving again is a conscious choice.
    assert lab_client.post(ADD, form_data(response)).status_code == 302
    assert (active().text, active().author) == ("Meu texto", lab_client.user)


def test_the_warning_comes_back_after_yet_another_change(lab_client):
    data = open_editor(lab_client)
    create("Segundo texto")
    response = save(lab_client, data, "Meu texto")
    third = create("Terceiro texto")
    response = lab_client.post(ADD, form_data(response))
    assert_refused(response, conflict(third.number), "Meu texto")
    assert lab_client.post(ADD, form_data(response)).status_code == 302


def test_the_conflict_comes_before_the_equal_text(lab_client):
    data = open_editor(lab_client)
    other = create("Segundo texto")
    assert_refused(save(lab_client, data, "Segundo texto"), conflict(other.number), "Segundo texto")


@pytest.mark.parametrize("base", [None, "", "x", "99"])
def test_without_a_valid_base_it_is_a_conflict(lab_client, base):
    data = {"text": "Meu texto"} | ({} if base is None else {"base": base})
    response = lab_client.post(ADD, data)
    assert_refused(response, conflict(1), "Meu texto")
    assert lab_client.post(ADD, form_data(response)).status_code == 302


# --- List and versions ---------------------------------------------------------------------------


def test_the_list_goes_from_the_newest_to_the_oldest(lab_client):
    second = create("Segundo texto", UserFactory(lab=True, full_name="Zenobia Quaresma"))
    third = create("Terceiro texto")
    response = lab_client.get(LIST)
    changelist = response.context["cl"]
    assert [version.number for version in changelist.result_list] == [
        third.number,
        second.number,
        1,
    ]
    assert changelist.list_display == [
        "action_checkbox",
        "number",
        "author_name",
        "created_at",
        "is_active",
    ]
    page = response.content.decode()
    assert '<td class="field-author_name">Zenobia Quaresma</td>' in page
    assert '<td class="field-author_name">Sistema</td>' in page
    assert page.count('alt="True"') == 1


def test_a_version_is_read_only(lab_client):
    version = create("# Segundo texto", UserFactory(lab=True, full_name="Zenobia Quaresma"))
    before = rows()
    url = admin_url(version, "change")
    response = lab_client.get(url)
    assert response.status_code == 200
    adminform = response.context["adminform"]
    assert set(adminform.form.fields) - set(adminform.readonly_fields) == set()
    page = response.content.decode()
    assert "# Segundo texto" in page
    assert "Zenobia Quaresma" in page
    assert "<textarea" not in page
    assert "easymde" not in page
    data = {"text": "Outro", "base": str(version.number), "is_active": ""}
    assert lab_client.post(url, data).status_code == 403
    assert rows() == before
    assert not entries()


def test_the_first_version_shows_the_system_as_author(lab_client):
    assert "Sistema" in lab_client.get(admin_url(first(), "change")).content.decode()


# --- Reactivate ----------------------------------------------------------------------------------


def test_reactivating_one_version(lab_client):
    second = create("Segundo texto")
    before = rows()
    response = bulk(lab_client, PromptVersion, "reactivate", [first()])
    assert response.status_code == 302
    assert rows() == {
        1: before[1] | {"is_active": True},
        second.number: before[second.number] | {"is_active": False},
    }
    [entry] = entries()
    assert (entry.user_id, entry.object_id, entry.action_flag) == (lab_client.user.pk, "1", CHANGE)
    assert entry.change_message == "Versão reativada."


@pytest.mark.parametrize("count", [0, 2])
def test_reactivating_needs_exactly_one(lab_client, count):
    create("Segundo texto")
    create("Terceiro texto")
    before = rows()
    chosen = PromptVersion.objects.filter(is_active=False)[:count]
    response = bulk(lab_client, PromptVersion, "reactivate", chosen, index="0")  # as a browser
    assert response.status_code == 302
    [message] = messages_of(response)
    assert "Nada mudou" in message or "Nenhum item foi modificado" in message
    assert rows() == before
    assert not entries()


def test_reactivating_the_active_version_only_informs(lab_client):
    second = create("Segundo texto")
    before = rows()
    response = bulk(lab_client, PromptVersion, "reactivate", [second])
    assert messages_of(response) == [f"A versão nº {second.number} já é a ativa. Nada mudou."]
    assert rows() == before
    assert not entries()


# --- Delete (FR-328) -----------------------------------------------------------------------------


def test_deleting_asks_first_and_keeps_the_evaluations(lab_client):
    second = create("Segundo texto")
    evaluation = AIEvaluationFactory(done=True, prompt_version=second)
    services.reactivate_prompt_version(first())
    url = admin_url(second, "delete")

    assert lab_client.get(url).status_code == 200
    assert second.number in rows()

    response = lab_client.post(url, {"post": "yes"})
    assert (response.status_code, response["Location"]) == (302, LIST)
    assert list(rows()) == [1]
    evaluation.refresh_from_db()
    assert evaluation.prompt_version is None
    [entry] = entries()
    assert (entry.action_flag, entry.object_id) == (DELETION, str(second.number))


def test_the_active_and_the_first_version_are_not_deleted(lab_client):
    second = create("Segundo texto")
    before = rows()
    for version in (second, first()):
        url = admin_url(version, "delete")
        assert lab_client.get(url).status_code == 403
        assert lab_client.post(url, {"post": "yes"}).status_code == 403
    assert rows() == before
    assert not entries()


def test_a_version_reactivated_during_the_deletion_stays(lab_client, monkeypatch):
    """The page decided with the old state; the service decides again under the lock."""
    second = create("Segundo texto")
    services.reactivate_prompt_version(first())
    delete = services.delete_prompt_version

    def reactivated_just_before(version):
        services.reactivate_prompt_version(version)
        delete(version)

    monkeypatch.setattr(services, "delete_prompt_version", reactivated_just_before)
    response = lab_client.post(admin_url(second, "delete"), {"post": "yes"})
    assert response.status_code == 403
    assert second.number in rows()
    assert not entries()


def test_there_is_no_bulk_deletion(lab_client):
    second = create("Segundo texto")
    services.reactivate_prompt_version(first())
    actions = lab_client.get(LIST).context["action_form"].fields["action"].choices
    assert [name for name, _ in actions if name] == ["reactivate"]
    bulk(lab_client, PromptVersion, "delete_selected", [second], post="yes")
    assert second.number in rows()
    assert not entries()


def test_a_deletion_refused_by_the_database(lab_client, monkeypatch):
    """An evaluation started to use the version now: the error comes at the end (R304)."""
    second = create("Segundo texto")
    services.reactivate_prompt_version(first())
    before = rows()
    delete = services.delete_prompt_version

    def refused(version):
        delete(version)
        raise IntegrityError

    monkeypatch.setattr(services, "delete_prompt_version", refused)
    response = lab_client.post(admin_url(second, "delete"), {"post": "yes"})
    assert (response.status_code, response["Location"]) == (302, LIST)
    assert messages_of(response) == [
        "Uma avaliação começou a usar esta versão agora. Tente excluir de novo."
    ]
    assert rows() == before
    assert not entries()


# --- Change log (SC-303) -------------------------------------------------------------------------


def test_every_change_is_logged_without_the_text(lab_client):
    save(lab_client, open_editor(lab_client), "Texto secreto")
    number = active().number
    bulk(lab_client, PromptVersion, "reactivate", [first()])
    lab_client.post(admin_url(PromptVersion(number=number), "delete"), {"post": "yes"})

    logged = entries()
    assert [(entry.action_flag, entry.object_id) for entry in logged] == [
        (ADDITION, str(number)),
        (CHANGE, "1"),
        (DELETION, str(number)),
    ]
    assert {entry.user_id for entry in logged} == {lab_client.user.pk}
    assert all(entry.action_time for entry in logged)
    assert logged[0].object_repr == f"Versão {number} do prompt"
    kept = json.dumps([[e.object_repr, e.change_message] for e in logged], ensure_ascii=False)
    assert "secreto" not in kept
    assert initial_text()[:20] not in kept
