"""Fake OpenAI-compatible server for development and tests (contracts/ai-evaluation.md, "Stub").

Standard library only. Behavior depends on markers anywhere in the request:

    [ai:fail]         HTTP 400 (permanent failure)
    [ai:unavailable]  HTTP 503 (transient failure)
    [ai:invalid]      HTTP 200 with a score outside 0-5 (invalid result)
    [ai:slow]         sleeps STUB_SLOW_SECONDS before answering normally

Both structured-output modes sent by Agno are accepted: ``response_format`` of type
``json_schema`` and the plain JSON mode (``json_object``). The last request body received on
``/chat/completions`` is returned by ``GET /_last_request`` so tests can check what was sent
(SC-007).
"""

import hashlib
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8000"))
SLOW_SECONDS = float(os.environ.get("STUB_SLOW_SECONDS", "150"))

_lock = threading.Lock()
_last_request: dict | None = None


def scores_for(text: str) -> dict:
    """Deterministic scores: the same input always yields the same evaluation."""
    digest = hashlib.sha256(text.encode()).digest()
    return {
        "cost_score": digest[0] % 6,
        "feasibility_score": digest[1] % 6,
        "execution_score": digest[2] % 6,
        "suggestions": "Sugestão de teste (stub): detalhe o escopo e os custos da proposta.",
    }


def completion(content: str) -> dict:
    return {
        "id": "chatcmpl-stub",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": "stub",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/_last_request":
            with _lock:
                if _last_request is None:
                    self._send(404, {"error": "no request received yet"})
                else:
                    self._send(200, _last_request)
        elif self.path == "/health":
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": "not found"})

    def do_DELETE(self) -> None:  # noqa: N802
        if self.path == "/_last_request":
            global _last_request
            with _lock:
                _last_request = None
            self._send(200, {"status": "cleared"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path not in ("/chat/completions", "/v1/chat/completions"):
            self._send(404, {"error": "not found"})
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            self._send(400, {"error": {"message": "invalid JSON body"}})
            return

        global _last_request
        with _lock:
            _last_request = body

        text = json.dumps(body, ensure_ascii=False)
        if "[ai:fail]" in text:
            self._send(400, {"error": {"message": "stub: permanent failure"}})
        elif "[ai:unavailable]" in text:
            self._send(503, {"error": {"message": "stub: service unavailable"}})
        elif "[ai:invalid]" in text:
            result = scores_for(text) | {"cost_score": 9}
            self._send(200, completion(json.dumps(result)))
        else:
            if "[ai:slow]" in text:
                time.sleep(SLOW_SECONDS)
            self._send(200, completion(json.dumps(scores_for(text), ensure_ascii=False)))

    def log_message(self, fmt: str, *args) -> None:
        # Request bodies are never logged; only the request line and status.
        print(f"{self.address_string()} {fmt % args}", flush=True)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()  # noqa: S104
