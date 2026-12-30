"""Base of the anonymity suite (T049; research R7, SC-006).

`secret_author` has data that appears nowhere else, so a plain text search in the whole response is
enough to find a leak.
"""

import pytest

from tests.conftest import logged_in
from tests.factories import UserFactory


@pytest.fixture
def secret_author(db):
    return UserFactory(
        full_name="Zenobia Quaresma Xavier",
        username="zqxavier",
        email="zqxavier@tre-pi.example",
        oidc_sub="sub-zq-9137",
    )


@pytest.fixture(params=["server", "management", "it"])
def outsider(request, db):
    """Everyone who must not learn who the author is. IT has no access of its own (FR-301)."""
    if request.param == "it":
        return logged_in(UserFactory(full_name="Pessoa da TI", email="ti1@tre-pi.example"))
    return logged_in(UserFactory(management=request.param == "management"))


@pytest.fixture
def assert_anonymous(secret_author):
    """Checks body and headers of a response, or any text."""

    def check(response, *extra):
        if isinstance(response, str):
            text = response
        else:
            body = b"".join(response) if response.streaming else response.content
            text = body.decode("utf-8", "replace") + str(dict(response.headers))
        text = text.lower()
        secrets = [
            *secret_author.full_name.split(),
            secret_author.username,
            secret_author.email,
            secret_author.oidc_sub,
            str(secret_author.pk),
            *extra,
        ]
        for secret in secrets:
            assert secret.lower() not in text, secret

    return check


# --- Route coverage (T146) -----------------------------------------------------------------------
# Every request made by this suite is recorded, so test_route_coverage.py can check that no route
# of the OpenAPI was left out. That file always runs last.

COVERAGE_FILE = "test_route_coverage.py"
EXERCISED = []  # (method, Django route, URL kwargs)


def pytest_collection_modifyitems(session, config, items):
    last = [item for item in items if item.path.name == COVERAGE_FILE]
    others = [item for item in items if item.path.name != COVERAGE_FILE]
    items[:] = others + last


@pytest.fixture(autouse=True)
def _record_routes():
    from django.core.signals import request_started
    from django.urls import Resolver404, resolve

    def record(sender, environ, **kwargs):
        try:
            match = resolve(environ["PATH_INFO"])
        except Resolver404:
            return
        EXERCISED.append((environ["REQUEST_METHOD"], match.route, match.kwargs))

    request_started.connect(record, dispatch_uid="anonymity-route-coverage")
    yield
    request_started.disconnect(dispatch_uid="anonymity-route-coverage")
