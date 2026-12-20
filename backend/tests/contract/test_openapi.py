"""The generated OpenAPI against contracts/api.md (T145).

`contracts/api.md` lives outside the backend image, so its tables are transcribed below: a change in
the contract must change this file too. Every route and schema of the contract has to be in the
OpenAPI, and the OpenAPI must not have routes or fields the contract does not know about.

Path parameters are compared by position only (`{id}` in the contract, `{idea_id}` in the code). A
path parameter with an `enum` stands for one route per value (`/roles/{role}` → `/roles/lab`).
"""

import re

import pytest

PAGED = {"items", "count"}

# --- Schemas (contracts/api.md, "Schemas") -------------------------------------------------------

AUTHOR = {"id", "name"}
IDEA_SUMMARY = {
    "id",
    "title",
    "status",
    "published_at",
    "average",
    "vote_count",
    "author",
    "is_hidden",
}
IDEA_DETAIL = IDEA_SUMMARY | {
    "description",
    "attachments",
    "voting_open",
    "discussion_open",
    "editable",
    "my_vote",
    "can_vote",
    "vote_block_reason",
    "can_prioritize",
    "allowed_transitions",
    "can_revert",
    "content_version",
}
ATTACHMENT = {"id", "name", "kind", "mime_type", "size_bytes", "metadata_stripped", "download_url"}
AI_EVALUATION = {
    "status",
    "cost_score",
    "feasibility_score",
    "execution_score",
    "suggestions",
    "skipped_attachments",
    "outdated",
    "requested_at",
    "completed_at",
    "disclaimer",
}
COMMENT = {"id", "parent_id", "hidden", "author", "text", "created_at", "replies"}
VOTER = {"id", "name"}
STATUS_CHANGE = {
    "from_status",
    "to_status",
    "actor",
    "actor_role",
    "actor_is_author",
    "is_revert",
    "justification",
    "created_at",
}
USER = {"id", "name", "email", "is_lab", "is_management", "is_active"}
CONFIG = {
    "max_attachments",
    "max_image_pdf_bytes",
    "max_video_bytes",
    "accepted_types",
    "privacy_contact",
    "email_retention_days",
    "access_refusal_retention_days",
    "ai_provider_notice",
    "login_provider",
}
VOTE_RESULT = {"average", "vote_count", "my_vote"}
RANKING_ITEM = IDEA_SUMMARY | {"ai", "ai_disclaimer"}
PARTICIPATION = {"ideas_published", "votes", "comments", "distinct_participants"}

NAMED_SCHEMAS = {
    "AuthorOut": AUTHOR,
    "IdeaSummaryOut": IDEA_SUMMARY,
    "IdeaDetailOut": IDEA_DETAIL,
    "AttachmentOut": ATTACHMENT,
    "AIEvaluationOut": AI_EVALUATION,
    "CommentOut": COMMENT,
    "VoterOut": VOTER,
    "StatusChangeOut": STATUS_CHANGE,
    "UserOut": USER,
}

# --- Endpoints (contracts/api.md, "Endpoints") ---------------------------------------------------
# (method, path) → {status: response body}. A body is a set of fields, ("list", fields),
# ("paged", fields), "map" (an object of integers) or None (no JSON body described).

LIST = "list"
PAGE = "paged"


def _role_routes():
    routes = {}
    for role in ("lab", "management"):
        routes[("GET", f"/roles/{role}")] = {200: (LIST, USER)}
        routes[("POST", f"/roles/{role}")] = {201: USER}
        routes[("DELETE", f"/roles/{role}/{{uid}}")] = {204: None}
    return routes


ENDPOINTS = {
    ("GET", "/config"): {200: CONFIG},
    ("GET", "/me"): {200: USER},
    ("GET", "/ideas"): {200: (PAGE, IDEA_SUMMARY)},
    ("POST", "/ideas"): {201: IDEA_DETAIL},
    ("GET", "/ideas/mine"): {200: (PAGE, IDEA_SUMMARY)},
    ("GET", "/ideas/{id}"): {200: IDEA_DETAIL},
    ("PATCH", "/ideas/{id}"): {200: IDEA_DETAIL | {"evaluation_cancelled"}},
    ("DELETE", "/ideas/{id}"): {204: None},
    ("POST", "/ideas/{id}/publish"): {200: IDEA_DETAIL},
    ("POST", "/ideas/{id}/attachments"): {201: ATTACHMENT | {"warnings", "evaluation_cancelled"}},
    ("DELETE", "/ideas/{id}/attachments/{aid}"): {200: {"evaluation_cancelled"}},
    ("GET", "/attachments/{aid}/download"): {200: None},
    ("GET", "/ideas/{id}/ai-evaluation"): {200: AI_EVALUATION, 204: None},
    ("POST", "/ideas/{id}/ai-evaluation"): {200: AI_EVALUATION, 202: AI_EVALUATION},
    ("PUT", "/ideas/{id}/vote"): {200: VOTE_RESULT},
    ("GET", "/ideas/{id}/voters"): {200: (PAGE, VOTER)},
    ("GET", "/ideas/{id}/comments"): {200: (LIST, COMMENT)},
    ("POST", "/ideas/{id}/comments"): {201: COMMENT},
    ("POST", "/ideas/{id}/transitions"): {200: IDEA_DETAIL},
    ("POST", "/ideas/{id}/transitions/revert"): {200: IDEA_DETAIL},
    ("GET", "/ideas/{id}/status-history"): {200: (LIST, STATUS_CHANGE)},
    ("POST", "/ideas/{id}/hide"): {200: IDEA_DETAIL},
    ("POST", "/ideas/{id}/restore"): {200: IDEA_DETAIL},
    ("POST", "/comments/{cid}/hide"): {200: COMMENT},
    ("POST", "/comments/{cid}/restore"): {200: COMMENT},
    ("GET", "/users"): {200: (PAGE, USER)},
    **_role_routes(),
    ("GET", "/dashboard/ranking"): {200: (PAGE, RANKING_ITEM)},
    ("GET", "/dashboard/status-counts"): {200: "map"},
    ("GET", "/dashboard/participation"): {200: PARTICIPATION},
}

# Query parameters and request bodies named in the contract.
PAGINATION = {"limit", "offset"}
QUERY = {
    ("GET", "/ideas"): {"q", "status", "sort", "include_hidden"} | PAGINATION,
    ("GET", "/ideas/mine"): PAGINATION,
    ("GET", "/ideas/{id}/voters"): PAGINATION,
    ("GET", "/users"): {"q"} | PAGINATION,
    ("GET", "/dashboard/ranking"): PAGINATION,
    ("GET", "/dashboard/participation"): {"from", "to"},
}
BODY = {
    ("POST", "/ideas"): {"title", "description"},
    ("PATCH", "/ideas/{id}"): {"title", "description"},
    ("POST", "/ideas/{id}/attachments"): {"file"},
    ("PUT", "/ideas/{id}/vote"): {"stars"},
    ("POST", "/ideas/{id}/comments"): {"text", "parent_id"},
    ("POST", "/ideas/{id}/transitions"): {"to_status", "as_role"},
    ("POST", "/ideas/{id}/transitions/revert"): {"justification"},
    ("POST", "/ideas/{id}/hide"): {"justification"},
    ("POST", "/ideas/{id}/restore"): {"justification"},
    ("POST", "/comments/{cid}/hide"): {"justification"},
    ("POST", "/comments/{cid}/restore"): {"justification"},
    **{("POST", f"/roles/{role}"): {"user_id"} for role in ("lab", "management")},
}
# Required fields of the request bodies ("obrigatória" in the contract).
REQUIRED_BODY = {
    ("POST", "/ideas"): {"title", "description"},
    ("POST", "/ideas/{id}/attachments"): {"file"},
    ("PUT", "/ideas/{id}/vote"): {"stars"},
    ("POST", "/ideas/{id}/comments"): {"text"},
    ("POST", "/ideas/{id}/transitions"): {"to_status"},
    ("POST", "/ideas/{id}/transitions/revert"): {"justification"},
    ("POST", "/ideas/{id}/hide"): {"justification"},
    ("POST", "/comments/{cid}/hide"): {"justification"},
    **{("POST", f"/roles/{role}"): {"user_id"} for role in ("lab", "management")},
}

# Closed sets of values written in the contract: (schema, field) → values.
ENUMS = {
    ("IdeaSummaryOut", "status"): {
        "DRAFT",
        "IN_REVIEW",
        "REVIEW_CLOSED",
        "SENT_TO_MANAGEMENT",
        "PRIORITIZED",
        "IN_EXECUTION",
        "IMPLEMENTED",
        "ARCHIVED",
    },
    ("AttachmentOut", "kind"): {"PDF", "IMAGE", "VIDEO"},
    ("AIEvaluationOut", "status"): {"PENDING", "RUNNING", "DONE", "FAILED"},
    ("IdeaDetailOut", "vote_block_reason"): {
        "VOTING_CLOSED",
        "AUTHOR",
        "LAB",
        "EMERGENCY_ADMIN",
        "FORMER_LAB",
    },
    ("ConfigOut", "login_provider"): {"KEYCLOAK", "GOOGLE"},
    ("AttachmentCreatedOut", "warnings"): {"SIGNATURE_REMOVED", "VIDEO_METADATA_KEPT"},
    ("TransitionIn", "as_role"): {"LAB", "MANAGEMENT"},
    ("CatalogFilters", "sort"): {"rating", "published"},
}

# Fields that may be null and must never be left out (🔒 and the others written `|null`).
NULLABLE = {
    ("IdeaSummaryOut", "author"),
    ("IdeaSummaryOut", "average"),
    ("IdeaSummaryOut", "published_at"),
    ("IdeaDetailOut", "author"),
    ("IdeaDetailOut", "my_vote"),
    ("IdeaDetailOut", "vote_block_reason"),
    ("CommentOut", "author"),
    ("CommentOut", "text"),
    ("CommentOut", "parent_id"),
    ("RankingItemOut", "author"),
    ("RankingItemOut", "ai"),
}


# --- Reading the OpenAPI -------------------------------------------------------------------------


@pytest.fixture(scope="module")
def openapi(django_db_blocker):
    from config.api import api

    with django_db_blocker.unblock():
        return api.get_openapi_schema()


def _resolve(spec, schema):
    while "$ref" in schema or len(schema.get("allOf", [])) == 1:
        if "allOf" in schema:
            schema = schema["allOf"][0]
        else:
            schema = spec["components"]["schemas"][schema["$ref"].rsplit("/", 1)[-1]]
    return schema


def _non_null(spec, schema):
    """The schema without the `null` branch of an `anyOf`."""
    schema = _resolve(spec, schema)
    options = [s for s in schema.get("anyOf", []) if s.get("type") != "null"]
    return _resolve(spec, options[0]) if len(options) == 1 else schema


def _shape(spec, schema):
    """The response body in the notation of ENDPOINTS."""
    schema = _resolve(spec, schema)
    if schema.get("type") == "array":
        return (LIST, set(_resolve(spec, schema["items"]).get("properties", {})))
    props = schema.get("properties", {})
    if set(props) == PAGED and props["items"].get("type") == "array":
        return (PAGE, set(_resolve(spec, props["items"]["items"]).get("properties", {})))
    if not props and "additionalProperties" in schema:
        return "map"
    return set(props)


def _normalize(path):
    return re.sub(r"\{[^}]+\}", "{}", path)


def _operations(spec):
    """(METHOD, normalized path) → operation, with enum path parameters expanded."""
    found = {}
    for raw_path, item in spec["paths"].items():
        assert raw_path.startswith("/api/v1/"), raw_path
        path = raw_path.removeprefix("/api/v1")
        for method, operation in item.items():
            paths = [path]
            for param in operation.get("parameters", []):
                values = _resolve(spec, param["schema"]).get("enum")
                if param["in"] == "path" and values:
                    token = "{" + param["name"] + "}"
                    paths = [p.replace(token, value) for p in paths for value in values]
            for concrete in paths:
                found[(method.upper(), _normalize(concrete))] = operation
    return found


def _contract(table):
    return {(method, _normalize(path)): value for (method, path), value in table.items()}


def _operation(spec, key):
    return _operations(spec)[_contract({key: None}).popitem()[0]]


def _body_schema(spec, operation):
    content = operation["requestBody"]["content"]
    media = content.get("application/json") or content.get("multipart/form-data")
    return _non_null(spec, media["schema"])


# --- Tests ---------------------------------------------------------------------------------------


def test_openapi_is_served_at_the_documented_address(user_client):
    response = user_client.get("/api/v1/openapi.json")

    assert response.status_code == 200
    assert response.json()["paths"]


def test_every_contract_route_is_in_the_openapi_and_nothing_else(openapi):
    generated = set(_operations(openapi))
    expected = set(_contract(ENDPOINTS))

    assert expected - generated == set(), "routes of the contract missing from the OpenAPI"
    assert generated - expected == set(), "routes of the OpenAPI missing from the contract"


@pytest.mark.parametrize("key", sorted(ENDPOINTS), ids=lambda key: " ".join(key))
def test_responses_match_the_contract(openapi, key):
    operation = _operation(openapi, key)
    responses = {int(code): body for code, body in operation["responses"].items()}

    assert set(responses) == set(ENDPOINTS[key])
    for status, expected in ENDPOINTS[key].items():
        content = responses[status].get("content", {}).get("application/json")
        if expected is None:
            assert content is None or not content["schema"], status
        else:
            assert _shape(openapi, content["schema"]) == expected, status


@pytest.mark.parametrize("key", sorted(QUERY), ids=lambda key: " ".join(key))
def test_query_parameters_match_the_contract(openapi, key):
    operation = _operation(openapi, key)
    names = {p["name"] for p in operation.get("parameters", []) if p["in"] == "query"}

    assert names == QUERY[key]


def test_routes_without_query_parameters_have_none(openapi):
    with_query = set(_contract(QUERY))
    for key, operation in _operations(openapi).items():
        if key not in with_query:
            assert not [p for p in operation.get("parameters", []) if p["in"] == "query"], key


@pytest.mark.parametrize("key", sorted(BODY), ids=lambda key: " ".join(key))
def test_request_bodies_match_the_contract(openapi, key):
    schema = _body_schema(openapi, _operation(openapi, key))

    assert set(schema["properties"]) == BODY[key]
    assert set(schema.get("required", [])) == REQUIRED_BODY.get(key, set())


def test_routes_without_a_body_in_the_contract_accept_none(openapi):
    with_body = set(_contract(BODY))
    for key, operation in _operations(openapi).items():
        if key not in with_body:
            assert "requestBody" not in operation, key


@pytest.mark.parametrize("name", sorted(NAMED_SCHEMAS))
def test_named_schemas_have_the_contract_fields(openapi, name):
    schema = openapi["components"]["schemas"][name]

    # A field with a default is always serialized, so it is never left out either.
    always_sent = set(schema["required"]) | {
        field for field, prop in schema["properties"].items() if "default" in prop
    }

    assert set(schema["properties"]) == NAMED_SCHEMAS[name]
    assert always_sent == NAMED_SCHEMAS[name], "no field may be left out"


@pytest.mark.parametrize("key", sorted(ENUMS), ids=lambda key: ".".join(key))
def test_closed_values_match_the_contract(openapi, key):
    name, field = key
    schema = _non_null(openapi, openapi["components"]["schemas"][name]["properties"][field])
    if schema.get("type") == "array":
        schema = _resolve(openapi, schema["items"])

    assert set(schema["enum"]) == ENUMS[key]


@pytest.mark.parametrize("key", sorted(NULLABLE), ids=lambda key: ".".join(key))
def test_nullable_fields_are_required_and_nullable(openapi, key):
    name, field = key
    schema = openapi["components"]["schemas"][name]
    branches = schema["properties"][field].get("anyOf", [])

    assert {"type": "null"} in branches
    assert field in schema["required"]


def test_the_author_is_only_ever_an_author_out(openapi):
    """🔒 fields carry only `{id, name}`: no e-mail, login or `sub` (research R7)."""
    for name, schema in openapi["components"]["schemas"].items():
        for field, prop in schema.get("properties", {}).items():
            if field in {"author", "actor"}:
                assert set(_non_null(openapi, prop)["properties"]) == AUTHOR, (name, field)
