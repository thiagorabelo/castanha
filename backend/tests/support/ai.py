"""Settings and helpers to run the real Agno against the Compose's ai-stub."""

import json
import urllib.request

STUB_URL = "http://ai-stub:8000"


def use_stub(settings, **overrides):
    values = {
        "AI_ENABLED": True,
        "LITELLM_BASE_URL": STUB_URL,
        "LITELLM_API_KEY": "stub-key",
        "AI_MODEL": "stub-model",
        "AI_STRUCTURED_OUTPUTS": True,
        "AI_SUPPORTS_VISION": False,
        "AI_TEMPERATURE": 0.2,
        "AI_TIMEOUT_SECONDS": 10,
        "AI_MAX_ATTEMPTS": 3,
        "AI_MAX_TIMEOUT_CYCLES": 3,
        "AI_STALE_MINUTES": 10,
        "AI_RETRY_BACKOFF_MAX_SECONDS": 300,
        "AI_PDF_MAX_CHARS": 20_000,
    }
    for name, value in (values | overrides).items():
        setattr(settings, name, value)


def _call(method):
    request = urllib.request.Request(f"{STUB_URL}/_last_request", method=method)  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=5) as response:  # noqa: S310
            return json.load(response)
    except urllib.error.HTTPError:
        return None


def last_request():
    """The last body received by the stub, or None."""
    return _call("GET")


def clear_last_request():
    _call("DELETE")
