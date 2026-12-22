"""A fake Keycloak: real RS256 signatures, simulated HTTP (research R10)."""

import json
import time
import uuid
from urllib.parse import parse_qs, urlsplit

import jwt
import requests
from cryptography.hazmat.primitives.asymmetric import rsa

from tests.support.settings import load_settings

KEYCLOAK_ENV = {
    "OIDC_ALLOWED_DOMAINS": "tre-pi.example",
    "OIDC_RP_CLIENT_ID": "castanha",
    "OIDC_RP_CLIENT_SECRET": "test-secret",
    "OIDC_ISSUER": "https://sso.test/realms/TRE-PI",
    "OIDC_OP_AUTHORIZATION_ENDPOINT": "https://sso.test/auth",
    "OIDC_OP_TOKEN_ENDPOINT": "https://sso.test/token",
    "OIDC_OP_JWKS_ENDPOINT": "https://sso.test/certs",
    "OIDC_OP_END_SESSION_ENDPOINT": "https://sso.test/logout",
}
# Fictitious: wrong check digit, unlike every CPF in infra/keycloak (research R2).
FAKE_CPF = "98765432101"
FAKE_VINCULO = "Vínculo fictício de teste"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _response(status, body):
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body).encode()
    return response


class FakeProvider:
    """Answers the token and JWKS endpoints; `login()` walks through the whole flow."""

    def __init__(self, settings, monkeypatch):
        for name, value in load_settings(**KEYCLOAK_ENV).items():
            if name.startswith("OIDC_"):
                setattr(settings, name, value)
        self.client_id = KEYCLOAK_ENV["OIDC_RP_CLIENT_ID"]
        self.issuer = KEYCLOAK_ENV["OIDC_ISSUER"]
        self.token_error = None
        self.jwks_error = None
        self.tokens = {}
        self.calls = []
        monkeypatch.setattr("mozilla_django_oidc.auth.requests.post", self._post)
        monkeypatch.setattr("mozilla_django_oidc.auth.requests.get", self._get)

    def _post(self, url, data=None, **kwargs):
        self.calls.append(url)
        if isinstance(self.token_error, Exception):
            raise self.token_error
        if self.token_error:
            return _response(self.token_error, {"error": "server_error"})
        return _response(200, {"access_token": "at", "id_token": self.tokens[data["code"]]})

    def _get(self, url, **kwargs):
        self.calls.append(url)
        if self.jwks_error:
            raise self.jwks_error
        jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key()))
        return _response(200, {"keys": [{**jwk, "kid": "k1", "alg": "RS256", "use": "sig"}]})

    def claims(self, **overrides):
        """Claims of a valid institutional account; None removes a claim."""
        now = int(time.time())
        claims = {
            "iss": self.issuer,
            "aud": self.client_id,
            "iat": now,
            "exp": now + 300,
            "sub": "sub-maria",
            "email": "maria.silva@tre-pi.example",
            "name": "Maria da Silva",
            "preferred_username": "maria.silva",
            # Sent by the production realm in the `profile` scope; never used (FR-111).
            "cpf": FAKE_CPF,
            "vinculoTre": FAKE_VINCULO,
        }
        claims |= overrides
        return {key: value for key, value in claims.items() if value is not None}

    def begin(self, client, path="/oidc/authenticate/"):
        response = client.get(path)
        assert response.status_code == 302
        query = parse_qs(urlsplit(response["Location"]).query)
        return {key: values[0] for key, values in query.items()}

    def callback(self, client, request_params, *, key=KEY, **overrides):
        code = uuid.uuid4().hex
        claims = self.claims(**{"nonce": request_params["nonce"], **overrides})
        self.tokens[code] = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "k1"})
        return client.get("/oidc/callback/", {"code": code, "state": request_params["state"]})

    def login(self, client, *, key=KEY, **overrides):
        return self.callback(client, self.begin(client), key=key, **overrides)

    @property
    def last_id_token(self):
        return list(self.tokens.values())[-1]
