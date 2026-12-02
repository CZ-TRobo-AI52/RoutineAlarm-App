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
        fake = _FakeResponse({
            "output_text": "R52_GATEWAY_OK",
            "usage": {
                "input_tokens": 10,
                "output_tokens": 5,
                "input_tokens_details": {
                    "cached_tokens": 0,
                    "cache_write_tokens": 0,
                    "cache_write_tokens_details": {"ttl_30m_tokens": 0, "ttl_12h_tokens": 0},
                },
            },
        })
        with patch("server.urllib.request.urlopen", return_value=fake) as upstream:
            status, body = _request("POST", "/self-test", {"pairing_code": os.environ["R52_PAIRING_CODE"]})
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(result["ok"])
        self.assertEqual(result["category"], "model_response_verified")
        self.assertEqual(upstream.call_count, 1)
        self.assertEqual(result["usage"]["input_tokens"], 10)
        self.assertEqual(result["usage"]["output_tokens"], 5)
        self.assertEqual(result["usage"]["cache_hit_rate"], 0.0)
        self.assertAlmostEqual(result["usage"]["estimated_cost_usd"], 0.00007)
        request = upstream.call_args.args[0]
        payload = json.loads(request.data)
        self.assertIs(payload["store"], False)
        self.assertEqual(payload["max_output_tokens"], 24)
        self.assertEqual(request.headers["Authorization"], "Bearer " + os.environ["OPENAI_API_KEY"])



class ResponseRequestPolicyTests(unittest.TestCase):
    def valid_request(self):
        return {
            "model": "gpt-6.2-sol",
            "input": [
                {
                    "role": "developer",
                    "content": [{
                        "type": "input_text",
                        "text": "Stable R52 policy.",
                        "prompt_cache_breakpoint": {"mode": "explicit"},
                    }],
                },
                {"role": "user", "content": "{\"task\":\"audit\"}"},
            ],
            "prompt_cache_options": {"mode": "explicit"},
            "reasoning": {"effort": "medium"},
            "max_output_tokens": 1800,
            "store": False,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "r52_plan",
                    "strict": True,
                    "schema": {"type": "object"},
                }
            },
        }

    def test_accepts_explicit_stable_prefix_breakpoint(self):
        self.assertIsNone(server.validate_response_request(self.valid_request()))

    def test_accepts_legacy_string_input_for_installed_clients(self):
        body = self.valid_request()
        body["input"] = "{\"task\":\"legacy\"}"
        body.pop("prompt_cache_options")
        body["instructions"] = "Legacy stable instructions."
        self.assertIsNone(server.validate_response_request(body))

    def test_rejects_cache_options_without_explicit_breakpoint(self):
        body = self.valid_request()
        body["input"][0]["content"][0].pop("prompt_cache_breakpoint")
        self.assertEqual(server.validate_response_request(body), (400, "developer_content_invalid"))

    def test_rejects_extended_cache_ttl_until_cost_policy_is_reviewed(self):
        body = self.valid_request()
        body["prompt_cache_options"] = {"mode": "explicit", "ttl": "12h"}
        self.assertEqual(server.validate_response_request(body), (400, "cache_options_invalid"))

    def test_rejects_explicit_breakpoint_without_explicit_mode(self):
        body = self.valid_request()
        body["prompt_cache_options"] = {"mode": "implicit"}
        self.assertEqual(server.validate_response_request(body), (400, "cache_options_invalid"))

    def test_rejects_unknown_fields(self):
        body = self.valid_request()
        body["prompt_cache_key"] = "unexpected-unreviewed-key"
        self.assertEqual(server.validate_response_request(body), (400, "unknown_request_field"))

    def test_rejects_provider_tools(self):
        body = self.valid_request()
        body["tools"] = [{"type": "function"}]
        self.assertEqual(server.validate_response_request(body), (400, "unknown_request_field"))

    def test_rejects_system_role(self):
        body = self.valid_request()
        body["input"][0]["role"] = "system"
        self.assertEqual(server.validate_response_request(body), (400, "input_role_invalid"))

    def test_rejects_non_string_role_without_crashing(self):
        body = self.valid_request()
        body["input"][0]["role"] = ["developer"]
        self.assertEqual(server.validate_response_request(body), (400, "input_role_invalid"))

    def test_rejects_non_string_reasoning_effort_without_crashing(self):
        body = self.valid_request()
        body["reasoning"]["effort"] = ["medium"]
        self.assertEqual(server.validate_response_request(body), (400, "reasoning_effort_invalid"))

    def test_rejects_boolean_output_budget(self):
        body = self.valid_request()
        body["max_output_tokens"] = True
        self.assertEqual(server.validate_response_request(body), (400, "output_budget_invalid"))

    def test_rejects_non_strict_output_schema(self):
        body = self.valid_request()
        body["text"]["format"]["strict"] = False
        self.assertEqual(server.validate_response_request(body), (400, "output_format_invalid"))

    def test_rejects_persistent_storage(self):
        body = self.valid_request()
        body["store"] = True
        self.assertEqual(server.validate_response_request(body), (400, "request_policy_violation"))


if __name__ == "__main__":
    unittest.main()
