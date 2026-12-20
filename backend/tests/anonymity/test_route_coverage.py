"""Every route of the OpenAPI is exercised by the anonymity suite (T146; SC-006, research R7).

The suite's conftest records each request it makes. A new route without an anonymity test fails
here. The check needs the whole suite in the same run: `pytest tests/anonymity` (or `pytest`).
"""

import re
from pathlib import Path

import pytest

from tests.anonymity.conftest import COVERAGE_FILE, EXERCISED

SUITE = Path(__file__).parent
PARAM = re.compile(r"<(?:[^:>]+:)?([^>]+)>")


@pytest.fixture
def whole_suite_ran(request):
    modules = {path.name for path in SUITE.glob("test_*.py")} - {COVERAGE_FILE}
    selected = {item.path.name for item in request.session.items if item.path.parent == SUITE}
    if missing := modules - selected:
        pytest.skip(f"run the whole anonymity suite; not selected: {sorted(missing)}")


def _enum_params(openapi):
    names = set()
    for item in openapi["paths"].values():
        for operation in item.values():
            for param in operation.get("parameters", []):
                if param["in"] == "path" and "enum" in param["schema"]:
                    names.add(param["name"])
    return names


def _documented(openapi, enums):
    """(METHOD, path) with enum parameters replaced by each value and the others by `{}`."""
    routes = set()
    for path, item in openapi["paths"].items():
        for method, operation in item.items():
            paths = [path]
            for param in operation.get("parameters", []):
                if param["in"] == "path" and param["name"] in enums:
                    token = "{" + param["name"] + "}"
                    paths = [p.replace(token, v) for p in paths for v in param["schema"]["enum"]]
            routes |= {(method.upper(), re.sub(r"\{[^}]+\}", "{}", p)) for p in paths}
    return routes


def _exercised(enums):
    def concrete(route, kwargs):
        def value(match):
            name = match.group(1)
            return str(kwargs[name]) if name in enums else "{}"

        return "/" + PARAM.sub(value, route)

    return {(method, concrete(route, kwargs)) for method, route, kwargs in EXERCISED}


def test_every_api_route_is_exercised_by_the_anonymity_suite(whole_suite_ran):
    from config.api import api

    openapi = api.get_openapi_schema()
    enums = _enum_params(openapi)
    missing = _documented(openapi, enums) - _exercised(enums)

    assert not missing, f"routes without an anonymity test: {sorted(missing)}"
