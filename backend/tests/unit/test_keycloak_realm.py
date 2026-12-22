"""The local Keycloak realm mirrors the TRE-PI production one (T196, ADR 0009, research R2).

The file is mounted read-only at /infra/keycloak by `x-backend` in compose.yaml.
"""

import json
from pathlib import Path

import pytest

REALM_FILE = Path("/infra/keycloak/tre-pi-realm.json")
DEFAULT_SCOPES = {"acr", "email", "profile", "roles", "web-origins"}
OPTIONAL_SCOPES = {"address", "phone", "offline_access", "microprofile-jwt"}
EXTRA_CLAIMS = ("cpf", "vinculoTre")


@pytest.fixture(scope="module")
def realm():
    return json.loads(REALM_FILE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def client(realm):
    (client,) = [c for c in realm["clients"] if c["clientId"] == "castanha"]
    return client


@pytest.fixture(scope="module")
def user_profile(realm):
    (provider,) = realm["components"]["org.keycloak.userprofile.UserProfileProvider"]
    (config,) = provider["config"]["kc.user.profile.config"]
    return {attribute["name"]: attribute for attribute in json.loads(config)["attributes"]}


def is_valid_cpf(digits):
    numbers = [int(d) for d in digits]
    for size in (9, 10):
        weights = range(size + 1, 1, -1)
        total = sum(n * w for n, w in zip(numbers[:size], weights, strict=True))
        if numbers[size] != (total * 10 % 11) % 10:
            return False
    return True


def test_cpf_check_digits():
    assert is_valid_cpf("52998224725")  # well-known valid example
    assert not is_valid_cpf("52998224700")


def test_client_scopes(realm, client):
    declared = {scope["name"] for scope in realm["clientScopes"]}
    assert DEFAULT_SCOPES | OPTIONAL_SCOPES <= declared
    assert set(client["defaultClientScopes"]) == DEFAULT_SCOPES
    assert set(client["optionalClientScopes"]) == OPTIONAL_SCOPES


def test_client_like_the_other_web_clients(client):
    assert client["publicClient"] is False
    assert client["standardFlowEnabled"] is True
    assert client["implicitFlowEnabled"] is False
    assert client["directAccessGrantsEnabled"] is False
    assert client["frontchannelLogout"] is True
    assert client["attributes"]["pkce.code.challenge.method"] == "S256"
    assert client["attributes"]["post.logout.redirect.uris"] == "http://localhost:8080/?saiu=1"


@pytest.mark.parametrize("name", EXTRA_CLAIMS)
def test_profile_scope_sends_cpf_and_vinculo(realm, name):
    (profile,) = [scope for scope in realm["clientScopes"] if scope["name"] == "profile"]
    (mapper,) = [m for m in profile["protocolMappers"] if m["name"] == name]
    assert mapper["protocolMapper"] == "oidc-usermodel-attribute-mapper"
    assert mapper["config"]["user.attribute"] == name
    assert mapper["config"]["claim.name"] == name
    assert mapper["config"]["id.token.claim"] == "true"


def test_login_options(realm):
    assert realm["registrationAllowed"] is False
    assert realm["resetPasswordAllowed"] is True
    assert realm["rememberMe"] is False
    assert realm["registrationEmailAsUsername"] is False
    assert realm["loginWithEmailAllowed"] is True
    assert realm["duplicateEmailsAllowed"] is False
    assert realm["verifyEmail"] is False
    assert realm["editUsernameAllowed"] is False


def test_forgot_password_mails_go_to_mailpit(realm):
    assert realm["smtpServer"]["host"] == "mailpit"


def test_sessions_and_tokens(realm):
    assert realm["ssoSessionIdleTimeout"] == 1800
    assert realm["ssoSessionMaxLifespan"] == 36000
    assert realm["accessTokenLifespan"] == 600
    assert realm["defaultSignatureAlgorithm"] == "RS256"


def test_localization(realm):
    assert realm["internationalizationEnabled"] is True
    assert realm["defaultLocale"] == "pt-BR"
    assert "pt-BR" in realm["supportedLocales"]


def test_email_editable_by_the_person(user_profile):
    assert set(user_profile["email"]["permissions"]["edit"]) == {"user", "admin"}


@pytest.mark.parametrize("name", EXTRA_CLAIMS)
def test_extra_attributes_only_for_admin(user_profile, name):
    assert user_profile[name]["permissions"] == {"view": ["admin"], "edit": ["admin"]}


def test_six_users_with_fictitious_cpf_and_vinculo(realm):
    users = {user["username"]: user for user in realm["users"]}
    assert set(users) == {"lab1", "gestor1", "servidor1", "servidor2", "ti1", "externo1"}
    cpfs = set()
    for user in users.values():
        (cpf,) = user["attributes"]["cpf"]
        (vinculo,) = user["attributes"]["vinculoTre"]
        assert len(cpf) == 11 and cpf.isdigit()
        assert not is_valid_cpf(cpf), "a fictitious CPF must never match a real person"
        assert vinculo.strip()
        cpfs.add(cpf)
    assert len(cpfs) == len(users)
