import os
import unittest

os.environ["R52_GATEWAY_SIGNING_SECRET"] = "test-signing-secret-" + ("x" * 48)
os.environ["R52_PAIRING_CODE"] = "test-pairing-code-" + ("y" * 24)
os.environ["OPENAI_API_KEY"] = "sk-test-placeholder"
os.environ["R52_ALLOWED_MODELS"] = "gpt-6.2-sol"

import server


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


if __name__ == "__main__":
    unittest.main()
