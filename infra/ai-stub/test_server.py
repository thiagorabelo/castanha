"""Smoke tests for the stub. Run: python -m unittest infra/ai-stub/test_server.py"""

import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

os.environ.setdefault("STUB_SLOW_SECONDS", "0.1")
import server  # noqa: E402


def post(base: str, title: str, response_format: dict) -> tuple[int, dict]:
    payload = {
        "model": "x",
        "messages": [{"role": "user", "content": title}],
        "response_format": response_format,
    }
    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as resp:  # noqa: S310
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as err:
        return err.code, json.load(err)


class StubTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_port}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def test_both_response_formats_return_valid_scores(self):
        for fmt in ({"type": "json_schema", "json_schema": {"name": "r"}}, {"type": "json_object"}):
            status, body = post(self.base, "Painel de filas", fmt)
            result = json.loads(body["choices"][0]["message"]["content"])
            self.assertEqual(status, 200)
            for key in ("cost_score", "feasibility_score", "execution_score"):
                self.assertIn(result[key], range(6))
            self.assertTrue(result["suggestions"])

    def test_is_deterministic(self):
        fmt = {"type": "json_object"}
        self.assertEqual(post(self.base, "mesma ideia", fmt), post(self.base, "mesma ideia", fmt))

    def test_markers(self):
        fmt = {"type": "json_object"}
        self.assertEqual(post(self.base, "x [ai:fail]", fmt)[0], 400)
        self.assertEqual(post(self.base, "x [ai:unavailable]", fmt)[0], 503)
        status, body = post(self.base, "x [ai:invalid]", fmt)
        self.assertEqual(status, 200)
        self.assertGreater(json.loads(body["choices"][0]["message"]["content"])["cost_score"], 5)
        self.assertEqual(post(self.base, "x [ai:slow]", fmt)[0], 200)

    def test_last_request_is_recorded(self):
        post(self.base, "ultima requisicao", {"type": "json_object"})
        with urllib.request.urlopen(self.base + "/_last_request") as resp:  # noqa: S310
            self.assertIn("ultima requisicao", json.dumps(json.load(resp)))


if __name__ == "__main__":
    unittest.main()
