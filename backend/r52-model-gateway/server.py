#!/usr/bin/env python3
"""Minimal, fail-closed gateway for Robo-AI52 Responses API calls.

Secrets are supplied only through the hosting platform's secret environment:
OPENAI_API_KEY, R52_PAIRING_CODE, R52_GATEWAY_SIGNING_SECRET.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8080"))
MAX_BODY = 128 * 1024
TOKEN_TTL_SECONDS = 15 * 60
MAX_OUTPUT_TOKENS = 4096
MAX_INPUT_CHARS = 64_000
RATE_WINDOW_SECONDS = 60
PAIR_RATE_LIMIT = 8
MODEL_RATE_LIMIT = 24
RATE_LOCK = threading.Lock()
RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def json_bytes(value: Any) -> bytes:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def configured() -> dict[str, bool]:
    return {
        "openai_api_key": bool(os.environ.get("OPENAI_API_KEY", "").strip()),
        "pairing_code": bool(os.environ.get("R52_PAIRING_CODE", "").strip()),
        "signing_secret": len(os.environ.get("R52_GATEWAY_SIGNING_SECRET", "")) >= 48,
        "allowed_models": bool(allowed_models()),
    }


def allowed_models() -> set[str]:
    return {item.strip() for item in os.environ.get("R52_ALLOWED_MODELS", "").split(",") if item.strip()}


def ready() -> bool:
    return all(configured().values())


def rate_allowed(key: str, limit: int) -> bool:
    now = time.monotonic()
    with RATE_LOCK:
        bucket = RATE_BUCKETS[key]
        while bucket and now - bucket[0] > RATE_WINDOW_SECONDS:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True


def issue_token(device_id: str) -> str:
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "iss": "r52-model-gateway",
        "aud": "r52-model-gateway",
        "sub": device_id,
        "scope": "responses:create",
        "iat": now,
        "exp": now + TOKEN_TTL_SECONDS,
    }
    signing_input = b64url(json_bytes(header)) + "." + b64url(json_bytes(payload))
    signature = hmac.new(
        os.environ["R52_GATEWAY_SIGNING_SECRET"].encode("utf-8"),
        signing_input.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return signing_input + "." + b64url(signature)


def verify_token(token: str) -> dict[str, Any] | None:
    try:
        header_part, payload_part, signature_part = token.split(".")
        signing_input = header_part + "." + payload_part
        expected = hmac.new(
            os.environ["R52_GATEWAY_SIGNING_SECRET"].encode("utf-8"),
            signing_input.encode("ascii"),
            hashlib.sha256,
        ).digest()
        actual = base64.urlsafe_b64decode(signature_part + "=" * (-len(signature_part) % 4))
        if not hmac.compare_digest(expected, actual):
            return None
        payload = json.loads(base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4)))
        if payload.get("iss") != "r52-model-gateway" or payload.get("aud") != "r52-model-gateway":
            return None
        if payload.get("scope") != "responses:create" or int(payload.get("exp", 0)) <= int(time.time()):
            return None
        if not re.fullmatch(r"[A-Za-z0-9._:-]{8,128}", str(payload.get("sub", ""))):
            return None
        return payload
    except Exception:
        return None


class Handler(BaseHTTPRequestHandler):
    server_version = "R52ModelGateway/0.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        # Never log headers, bodies, pairing codes, model prompts, or upstream errors.
        super().log_message("%s", fmt % args)

    def send_json(self, status: int, value: Any) -> None:
        body = json_bytes(value)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict[str, Any] | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BODY:
                return None
            value = json.loads(self.rfile.read(length))
            return value if isinstance(value, dict) else None
        except Exception:
            return None

    def do_GET(self) -> None:
        if self.path == "/health":
            self.send_json(200, {"status": "alive"})
            return
        if self.path == "/ready":
            status = 200 if ready() else 503
            self.send_json(status, {"ready": ready(), "configured": configured()})
            return
        self.send_json(404, {"error": "not_found"})

    def do_POST(self) -> None:
        if self.path == "/v1/r52/session":
            self.create_session()
            return
        if self.path == "/v1/r52/responses":
            self.proxy_responses()
            return
        self.send_json(404, {"error": "not_found"})

    def create_session(self) -> None:
        if not configured()["pairing_code"] or not configured()["signing_secret"]:
            self.send_json(503, {"error": "gateway_not_configured"})
            return
        if not rate_allowed("pair:" + (self.client_address[0] or "unknown"), PAIR_RATE_LIMIT):
            self.send_json(429, {"error": "rate_limited"})
            return
        body = self.read_json()
        if body is None:
            self.send_json(400, {"error": "invalid_request"})
            return
        supplied = str(body.get("pairing_code", ""))
        expected = os.environ["R52_PAIRING_CODE"]
        device_id = str(body.get("device_id", ""))
        if not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
            self.send_json(401, {"error": "invalid_pairing"})
            return
        if not re.fullmatch(r"[A-Za-z0-9._:-]{8,128}", device_id):
            self.send_json(400, {"error": "invalid_device_id"})
            return
        self.send_json(200, {"access_token": issue_token(device_id), "expires_in": TOKEN_TTL_SECONDS})

    def proxy_responses(self) -> None:
        if not ready():
            self.send_json(503, {"error": "gateway_not_ready"})
            return
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            self.send_json(401, {"error": "unauthorized"})
            return
        claims = verify_token(auth[7:].strip())
        if claims is None:
            self.send_json(401, {"error": "unauthorized"})
            return
        device_id = str(claims["sub"])
        if not rate_allowed("model:" + device_id, MODEL_RATE_LIMIT):
            self.send_json(429, {"error": "rate_limited"})
            return
        body = self.read_json()
        if body is None:
            self.send_json(400, {"error": "invalid_request"})
            return
        model = str(body.get("model", ""))
        if model not in allowed_models():
            self.send_json(403, {"error": "model_not_allowed"})
            return
        if body.get("store") is not False or "tools" in body:
            self.send_json(400, {"error": "request_policy_violation"})
            return
        if int(body.get("max_output_tokens", 0)) not in range(1, MAX_OUTPUT_TOKENS + 1):
            self.send_json(400, {"error": "output_budget_invalid"})
            return
        if len(str(body.get("input", ""))) > MAX_INPUT_CHARS or len(str(body.get("instructions", ""))) > 8000:
            self.send_json(413, {"error": "request_too_large"})
            return
        upstream = urllib.request.Request(
            "https://api.openai.com/v1/responses",
            data=json_bytes(body),
            headers={
                "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(upstream, timeout=60) as response:
                payload = response.read(MAX_BODY + 1)
                if len(payload) > MAX_BODY:
                    self.send_json(502, {"error": "upstream_response_too_large"})
                    return
                self.send_response(response.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(payload)
        except urllib.error.HTTPError as error:
            # Do not echo upstream response bodies; they can contain sensitive diagnostic data.
            self.send_json(error.code if 400 <= error.code < 500 else 502, {"error": "model_provider_error"})
        except Exception:
            self.send_json(502, {"error": "model_provider_unavailable"})


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
