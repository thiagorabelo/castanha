"""Versions of the prompt: create, reactivate and delete (FR-315, FR-317, FR-328, R304)."""

import threading
import time

import pytest
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from apps.accounts.services import erase_personal_data
from apps.ai_evaluation import services
from apps.ai_evaluation.models import AIEvaluation, PromptVersion
from config.errors import DomainError
from tests.factories import AIEvaluationFactory, UserFactory
from tests.support.prompts import initial_text

pytestmark = pytest.mark.django_db


@pytest.fixture
def member(db):
    return UserFactory(lab=True)


def active_numbers():
    return list(PromptVersion.objects.filter(is_active=True).values_list("number", flat=True))


def rows():
    return {row["number"]: row for row in PromptVersion.objects.values()}


def test_the_system_starts_with_version_1():
    version = PromptVersion.objects.get()
    assert (version.number, version.is_active, version.author) == (1, True, None)
    assert version.text == initial_text()


# --- Create --------------------------------------------------------------------------------------


def test_creating_replaces_the_active_version(member):
    before = timezone.now()
    second = services.create_prompt_version(member, "Segundo texto")
    third = services.create_prompt_version(member, "Terceiro texto")
    third.refresh_from_db()
    assert third.number > second.number > 1
    assert (third.text, third.author, third.is_active) == ("Terceiro texto", member, True)
    assert before <= third.created_at <= timezone.now()
    assert active_numbers() == [third.number]


def test_creating_does_not_change_the_other_versions(member):
    second = services.create_prompt_version(member, "Segundo texto")
    before = rows()
    services.create_prompt_version(UserFactory(lab=True), "Terceiro texto")
    after = rows()
    assert after[1] == before[1]
    assert after[second.number] == before[second.number] | {"is_active": False}


def test_the_text_of_an_old_version_is_accepted(member):
    services.create_prompt_version(member, "Segundo texto")
    assert services.create_prompt_version(member, initial_text()).number > 2


def test_the_database_allows_a_single_active_version():
    with pytest.raises(IntegrityError), transaction.atomic():
        PromptVersion.objects.create(text="Outra", is_active=True)


def test_the_service_normalizes_the_text(member):
    version = services.create_prompt_version(member, " \r\n Um\r\nDois\rTrês \n")
    version.refresh_from_db()
    assert version.text == "Um\nDois\nTrês"


def test_the_limit_ignores_the_ends_and_counts_a_line_break_once(member):
    text = "a\r\n" * 4_999 + "ab"
    version = services.create_prompt_version(member, f"  {text}  ")
    assert len(version.text) == 10_000


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "Escreva o texto do prompt."),
        (" \r\n\t ", "Escreva o texto do prompt."),
        ("x" * 10_001, "O texto tem 10.001 caracteres. O limite é 10.000."),
    ],
)
def test_refused_texts(member, text, message):
    before = rows()
    with pytest.raises(DomainError) as error:
        services.create_prompt_version(member, text)
    assert error.value.message == message
    assert rows() == before


def test_the_author_is_required():
    before = rows()
    with pytest.raises(ValueError, match="author"):
        services.create_prompt_version(None, "Texto")
    assert rows() == before


# --- Reactivate ----------------------------------------------------------------------------------


def test_reactivating_does_not_copy_the_text(member):
    second = services.create_prompt_version(member, "Segundo texto")
    before = rows()
    assert services.reactivate_prompt_version(PromptVersion.objects.get(pk=1)) is True
    assert rows() == {
        1: before[1] | {"is_active": True},
        second.number: before[second.number] | {"is_active": False},
    }


def test_reactivating_the_active_version_changes_nothing(member):
    second = services.create_prompt_version(member, "Segundo texto")
    before = rows()
    assert services.reactivate_prompt_version(second) is False
    assert rows() == before


# --- Delete --------------------------------------------------------------------------------------


def test_the_active_and_the_first_version_cannot_be_deleted(member):
    second = services.create_prompt_version(member, "Segundo texto")
    before = rows()
    for version in (second, PromptVersion.objects.get(pk=1)):
        with pytest.raises(DomainError, match="prompt_version_not_deletable"):
            services.delete_prompt_version(version)
    assert rows() == before


def test_deletion_is_decided_by_the_stored_state(member):
    """The page may have been opened before someone reactivated the version."""
    stale = services.create_prompt_version(member, "Segundo texto")
    stale.is_active = False
    with pytest.raises(DomainError, match="prompt_version_not_deletable"):
        services.delete_prompt_version(stale)
    assert PromptVersion.objects.filter(pk=stale.pk).exists()


def test_evaluations_survive_the_deletion_without_the_version(member):
    second = services.create_prompt_version(member, "Segundo texto")
    evaluation = AIEvaluationFactory(done=True, prompt_version=second)
    other = AIEvaluationFactory(done=True, prompt_version_id=1)
    services.reactivate_prompt_version(PromptVersion.objects.get(pk=1))
    services.delete_prompt_version(second)
    assert not PromptVersion.objects.filter(pk=second.pk).exists()
    stored = AIEvaluation.objects.get(pk=evaluation.pk)
    assert stored.prompt_version is None
    for name in ("status", "cost_score", "feasibility_score", "execution_score", "suggestions"):
        assert getattr(stored, name) == getattr(evaluation, name), name
    other.refresh_from_db()
    assert other.prompt_version_id == 1


def test_numbers_are_never_reused(member):
    last = services.create_prompt_version(member, "Segundo texto")
    number = last.number
    services.reactivate_prompt_version(PromptVersion.objects.get(pk=1))
    services.delete_prompt_version(last)
    assert services.create_prompt_version(member, "Terceiro texto").number > number


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("reset_sequences", [False, True])
def test_the_first_version_survives_the_cleaning_of_a_test(reset_sequences):
    """The `flush` that ends every test with `transaction=True`, and the sequence after it."""
    last = PromptVersion.objects.create(text="Outra").number
    call_command("flush", interactive=False, verbosity=0, reset_sequences=reset_sequences)
    version = PromptVersion.objects.get()
    assert (version.number, version.is_active, version.text) == (1, True, initial_text())
    following = PromptVersion.objects.create(text="Outra").number
    assert following > (1 if reset_sequences else last)


# --- People --------------------------------------------------------------------------------------


def test_erasing_the_author_keeps_the_version(member):
    version = services.create_prompt_version(member, "Segundo texto")
    name = member.full_name
    erase_personal_data(UserFactory(lab=True), member)
    version = PromptVersion.objects.get(pk=version.pk)
    assert (version.author_id, version.text, version.is_active) == (
        member.pk,
        "Segundo texto",
        True,
    )
    assert version.author.full_name != name


def test_the_name_of_a_version_shows_neither_the_author_nor_the_text(member):
    """It is copied to the admin log."""
    version = services.create_prompt_version(member, "Segundo texto")
    assert str(version) == f"Versão {version.number} do prompt"


# --- Concurrency ---------------------------------------------------------------------------------


def overlap(first, second):
    """Runs both in their own connections; `second` starts while `first` is not committed yet."""
    applied = threading.Event()
    finished, errors = [], []

    def hold():
        with transaction.atomic():
            first()
            applied.set()
            time.sleep(0.5)
            finished.append("first")

    def wait():
        applied.wait(5)
        second()
        finished.append("second")

    def guarded(step):
        try:
            step()
        except Exception as error:
            errors.append(error)
        finally:
            connection.close()

    threads = [threading.Thread(target=guarded, args=(step,)) for step in (hold, wait)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    assert finished == ["first", "second"]


@pytest.mark.django_db(transaction=True)
def test_simultaneous_creations_are_applied_one_after_the_other():
    people = [UserFactory(lab=True), UserFactory(lab=True)]
    overlap(
        lambda: services.create_prompt_version(people[0], "Texto A"),
        lambda: services.create_prompt_version(people[1], "Texto B"),
    )
    assert PromptVersion.objects.count() == 3
    assert PromptVersion.objects.get(is_active=True).text == "Texto B"


@pytest.mark.django_db(transaction=True)
def test_simultaneous_reactivations_are_applied_one_after_the_other():
    member = UserFactory(lab=True)
    second, third, _ = (services.create_prompt_version(member, text) for text in "ABC")
    overlap(
        lambda: services.reactivate_prompt_version(second),
        lambda: services.reactivate_prompt_version(third),
    )
    assert active_numbers() == [third.number]
