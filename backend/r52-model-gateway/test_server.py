import http.client
import json
import os
import threading
import unittest
from urllib.parse import urlencode
from unittest.mock import patch

os.environ["R52_GATEWAY_SIGNING_SECRET"] = "test-signing-secret-" + ("x" * 48)
os.environ["R52_PAIRING_CODE"] = "test-pairing-code-" + ("y" * 24)
os.environ["OPENAI_API_KEY"] = "sk-test-placeholder"
os.environ["R52_ALLOWED_MODELS"] = "gpt-6.2-sol"

import server


class _FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _limit=-1):
        return json.dumps(self.payload).encode("utf-8")


def _request(method, path, body=None):
    httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        connection = http.client.HTTPConnection("127.0.0.1", httpd.server_port, timeout=3)
        encoded = urlencode(body) if body is not None else None
        headers = {"Content-Type": "application/x-www-form-urlencoded"} if encoded else {}
        connection.request(method, path, body=encoded, headers=headers)
        response = connection.getresponse()
        result = response.status, response.read()
        connection.close()
        return result
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)


class GatewayTokenTests(unittest.TestCase):
    def test_issued_token_is_scoped_and_valid(self):
        token = server.issue_token("android-device-1234")
        claims = server.verify_token(token)
        self.assertIsNotNone(claims)
        self.assertEqual(claims["sub"], "android-device-1234")
        self.assertEqual(claims["scope"], "responses:create")
        self.assertEqual(claims["aud"], "r52-model-gateway")

    def test_tampered_signature_is_rejected(self):
        token = server.issue_token("android-device-1234")
        head, body, signature = token.split(".")
        replacement = ("A" if signature[0] != "A" else "B") + signature[1:]
        self.assertIsNone(server.verify_token(head + "." + body + "." + replacement))

    def test_model_allowlist_is_exact(self):
        self.assertIn("gpt-6.2-sol", server.allowed_models())
        self.assertNotIn("gpt-6.2-astra", server.allowed_models())

    def test_readiness_requires_all_gateway_secrets(self):
        self.assertTrue(server.ready())
        original = os.environ.pop("OPENAI_API_KEY")
        try:
            self.assertFalse(server.ready())
        finally:
            os.environ["OPENAI_API_KEY"] = original


class GatewaySelfTestTests(unittest.TestCase):
    def test_ready_accepts_tracking_query_parameters(self):
        status, body = _request("GET", "/ready?utm_source=chatgpt.com")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ready"])

    def test_self_test_rejects_invalid_pairing_without_upstream_call(self):
        with patch("server.urllib.request.urlopen") as upstream:
            status, body = _request("POST", "/self-test", {"pairing_code": "wrong"})
        self.assertEqual(status, 401)
        self.assertEqual(json.loads(body)["category"], "invalid_pairing")
        upstream.assert_not_called()

    def test_self_test_makes_one_nonstored_model_request(self):
        fake = _FakeResponse({"output_text": "R52_GATEWAY_OK"})
        with patch("server.urllib.request.urlopen", return_value=fake) as upstream:
            status, body = _request("POST", "/self-test", {"pairing_code": os.environ["R52_PAIRING_CODE"]})
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(result["ok"])
        self.assertEqual(result["category"], "model_response_verified")
        self.assertEqual(upstream.call_count, 1)
        request = upstream.call_args.args[0]
        payload = json.loads(request.data)
        self.assertIs(payload["store"], False)
        self.assertEqual(payload["max_output_tokens"], 24)
        self.assertEqual(request.headers["Authorization"], "Bearer " + os.environ["OPENAI_API_KEY"])


if __name__ == "__main__":
    unittest.main()
