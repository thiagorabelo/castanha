"""Logs carry internal ids only (T017, FR-104)."""

import io
import logging

import pytest
import requests
from celery import shared_task
from celery.signals import setup_logging
from django.db import connection

from apps.accounts.models import User
from tests.factories import UserFactory
from tests.support.oidc import FAKE_CPF, FAKE_VINCULO

SECRET_TITLE = "Painel secreto de filas"


@pytest.fixture
def log():
    """Everything the configured console handler writes."""
    handler = logging.getHandlerByName("console")
    stream = io.StringIO()
    previous = handler.setStream(stream)
    yield stream.getvalue
    handler.setStream(previous)


@pytest.fixture
def person(db):
    return UserFactory(full_name="Maria Zenóbia", username="zenobia")


def assert_clean(text, *extra):
    assert text.strip(), "nothing was logged: the test would prove nothing"
    for secret in ("Zenóbia", "zenobia", "@", SECRET_TITLE, *extra):
        assert secret not in text


@pytest.mark.urls("tests.support.api_urls")
def test_unhandled_exception(client, person, log):
    client.force_login(person)
    assert client.get("/api/v1/boom", {"text": SECRET_TITLE}).status_code == 500
    assert_clean(log())
    assert "RuntimeError" in log() and "api_urls.py" in log()


@pytest.mark.urls("tests.support.api_urls")
@pytest.mark.django_db(transaction=True)
def test_sql_error(client, person, log):
    client.force_login(person)
    assert client.get("/api/v1/sql-boom").status_code == 500
    assert_clean(log())
    assert "IntegrityError" in log()


@shared_task(name="tests.failing")
def failing(title, email=None):
    raise ValueError(f"{title} {email}")


@shared_task(name="tests.returning")
def returning(title):
    return title


def test_celery_tasks(log):
    failing.apply(args=[SECRET_TITLE], kwargs={"email": "zenobia@tre-pi.example"})
    returning.apply(args=[SECRET_TITLE])
    assert_clean(log())
    assert "tests.failing" in log() and "ValueError" in log()
    assert "tests.returning" in log()


def test_celery_uses_the_same_logging_configuration():
    assert setup_logging.receivers, "Celery would install its own handlers"


def test_text_arguments_and_email_in_messages(log):
    logger = logging.getLogger("apps.ideas")
    logger.warning("idea %s: %s", "9f0c5c1e-0000-4000-8000-000000000000", SECRET_TITLE)
    logger.warning("user zenobia@tre-pi.example")
    logger.warning("attachment %(name)s", {"name": SECRET_TITLE})
    assert_clean(log())
    assert "9f0c5c1e-0000-4000-8000-000000000000" in log()


def test_chained_exceptions(log):
    try:
        try:
            raise KeyError(SECRET_TITLE)
        except KeyError as exc:
            raise ValueError("Zenóbia") from exc
    except ValueError:
        logging.getLogger("apps.ideas").exception("failed")
    assert_clean(log())
    assert "KeyError" in log() and "ValueError" in log()


def test_development_server_omits_the_query_string(log):
    logging.getLogger("django.server").info(
        '"%s" %s %s', "GET /api/v1/users?q=Zen%C3%B3bia HTTP/1.1", "200", "10"
    )
    assert "Zen" not in log()
    assert "GET /api/v1/users" in log() and "200" in log()


def test_sql_is_never_logged(person, log):
    logging.getLogger("django.db.backends").debug("(%.3f) %s; args=%s", 0.1, "SELECT", "Zenóbia")
    assert log() == ""


@pytest.mark.django_db
def test_refused_and_failed_logins(client, keycloak, log):
    keycloak.login(client, email="zenobia@fora.example", name="Maria Zenóbia")
    assert "fora.example" not in log()
    UserFactory(email="zenobia@tre-pi.example", username="other")
    keycloak.login(client, email="zenobia@tre-pi.example", preferred_username="zenobia")
    keycloak.token_error = requests.ConnectionError("zenobia@tre-pi.example")
    keycloak.login(client)
    keycloak.token_error = 400
    keycloak.login(client)
    assert_clean(log())
    assert User.objects.count() == 1


@pytest.fixture
def debug_log(log):
    """The same output with every logger at DEBUG, SQL with its parameters included (T198)."""
    connection.force_debug_cursor = True
    names = ["", "django", "django.request", "django.db.backends", "mozilla_django_oidc"]
    loggers = [logging.getLogger(name) for name in names]
    previous = [logger.level for logger in loggers]
    for logger in loggers:
        logger.setLevel(logging.DEBUG)
    yield log
    for logger, level in zip(loggers, previous, strict=True):
        logger.setLevel(level)
    connection.force_debug_cursor = False


@pytest.mark.django_db
def test_login_and_logout_never_log_cpf_or_vinculo(client, keycloak, debug_log):
    """FR-104, FR-111: not even with DEBUG on, nor inside the ID token."""
    keycloak.login(client)
    token = keycloak.last_id_token
    assert client.get("/api/v1/me").status_code == 200
    assert client.post("/oidc/logout/").status_code == 302
    text = debug_log()
    # The session, with the ID token, is written and deleted by queries logged at DEBUG.
    assert "DEBUG django.db.backends" in text, "no SQL was logged: the test would prove nothing"
    for secret in (FAKE_CPF, FAKE_VINCULO, token, token.split(".")[1]):
        assert secret not in text
