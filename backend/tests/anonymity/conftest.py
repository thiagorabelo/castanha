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


@pytest.fixture(params=["server", "management", "emergency"])
def outsider(request, db, settings):
    """Everyone who must not learn who the author is."""
    user = UserFactory(management=request.param == "management")
    if request.param == "emergency":
        settings.EMERGENCY_ADMIN_USERS = [user.email]
    return logged_in(user)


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
