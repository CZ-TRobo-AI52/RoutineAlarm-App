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
from urllib.parse import parse_qs, urlsplit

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


def summarize_usage(model: str, usage: Any) -> dict[str, Any] | None:
    if not isinstance(usage, dict):
        return None
    details = usage.get("input_tokens_details")
    if not isinstance(details, dict):
        return None

    def token_count(value: Any) -> int | None:
        return value if type(value) is int and value >= 0 else None

    input_tokens = token_count(usage.get("input_tokens"))
    output_tokens = token_count(usage.get("output_tokens"))
    cached_tokens = token_count(details.get("cached_tokens"))
    cache_write_tokens = token_count(details.get("cache_write_tokens"))
    ttl = details.get("cache_write_tokens_details")
    if None in (input_tokens, output_tokens, cached_tokens, cache_write_tokens):
        return None
    if not isinstance(ttl, dict):
        if cache_write_tokens:
            return None
        ttl = {}
    write_30m = token_count(ttl.get("ttl_30m_tokens", 0))
    write_12h = token_count(ttl.get("ttl_12h_tokens", 0))
    if write_30m is None or write_12h is None:
        return None
    if cached_tokens + cache_write_tokens > input_tokens:
        return None
    if write_30m + write_12h != cache_write_tokens:
        return None

    summary = {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cached_input_tokens": cached_tokens,
        "cache_write_tokens": cache_write_tokens,
        "cache_write_tokens_30m": write_30m,
        "cache_write_tokens_12h": write_12h,
        "cache_hit_rate": (cached_tokens / input_tokens) if input_tokens else 0.0,
    }
    # Standard GPT-6.2 Sol prices per million tokens, checked 2026-12-02.
    if model == "gpt-6.2-sol":
        ordinary = input_tokens - cached_tokens - cache_write_tokens
        cost = (
            ordinary * 2.00
            + cached_tokens * 0.10
            + write_30m * 2.50
            + write_12h * 5.00
            + output_tokens * 10.00
        ) / 1_000_000
        summary["estimated_cost_usd"] = cost
        summary["pricing_version"] = "openai-standard-2026-12-02"
    else:
        summary["estimated_cost_usd"] = None
        summary["pricing_version"] = None
    return summary


def validate_response_request(body: dict[str, Any]) -> tuple[int, str] | None:
    """Validate the narrow Android planner contract before forwarding to OpenAI."""
    allowed_fields = {
        "model", "input", "reasoning", "max_output_tokens", "store", "text",
        "instructions",  # Backward compatibility for already-installed app builds.
        "prompt_cache_options",
    }
    if set(body) - allowed_fields:
        return 400, "unknown_request_field"
    model = body.get("model")
    if not isinstance(model, str) or model not in allowed_models():
        return 403, "model_not_allowed"
    if body.get("store") is not False:
        return 400, "request_policy_violation"
    output_budget = body.get("max_output_tokens")
    if type(output_budget) is not int or not 1 <= output_budget <= MAX_OUTPUT_TOKENS:
        return 400, "output_budget_invalid"

    input_value = body.get("input")
    explicit_breakpoint_found = False
    if isinstance(input_value, str):
        input_chars = len(input_value)
        if not input_value.strip():
            return 400, "input_invalid"
    elif isinstance(input_value, list):
        if not 1 <= len(input_value) <= 16:
            return 400, "input_invalid"
        input_chars = 0
        for item in input_value:
            if not isinstance(item, dict) or set(item) != {"role", "content"}:
                return 400, "input_item_invalid"
            role = item.get("role")
            if not isinstance(role, str) or role not in {"developer", "user"}:
                return 400, "input_role_invalid"
            message_content = item.get("content")
            if role == "developer" and isinstance(message_content, list):
                if len(message_content) != 1 or not isinstance(message_content[0], dict):
                    return 400, "developer_content_invalid"
                block = message_content[0]
                if set(block) != {"type", "text", "prompt_cache_breakpoint"}:
                    return 400, "developer_content_invalid"
                if block.get("type") != "input_text" or not isinstance(block.get("text"), str) or not block["text"].strip():
                    return 400, "developer_content_invalid"
                breakpoint = block.get("prompt_cache_breakpoint")
                if not isinstance(breakpoint, dict) or breakpoint != {"mode": "explicit"}:
                    return 400, "cache_breakpoint_invalid"
                explicit_breakpoint_found = True
                input_chars += len(block["text"])
            elif isinstance(message_content, str) and message_content.strip():
                input_chars += len(message_content)
            else:
                return 400, "input_content_invalid"
    else:
        return 400, "input_invalid"
    if input_chars > MAX_INPUT_CHARS:
        return 413, "request_too_large"

    cache_options = body.get("prompt_cache_options")
    if cache_options is not None:
        if not isinstance(cache_options, dict) or cache_options != {"mode": "explicit"}:
            return 400, "cache_options_invalid"
        if not explicit_breakpoint_found:
            return 400, "cache_breakpoint_missing"
    elif explicit_breakpoint_found:
        return 400, "cache_options_missing"

    legacy_instructions = body.get("instructions")
    if legacy_instructions is not None and (
        not isinstance(legacy_instructions, str) or len(legacy_instructions) > 8000
    ):
        return 413, "request_too_large"

    reasoning = body.get("reasoning")
    if not isinstance(reasoning, dict) or set(reasoning) != {"effort"}:
        return 400, "reasoning_invalid"
    effort = reasoning.get("effort")
    if not isinstance(effort, str) or effort not in {"low", "medium", "high", "xhigh"}:
        return 400, "reasoning_effort_invalid"

    text_config = body.get("text")
    if not isinstance(text_config, dict) or set(text_config) != {"format"}:
        return 400, "text_config_invalid"
    output_format = text_config.get("format")
    if not isinstance(output_format, dict):
        return 400, "output_format_invalid"
    if (
        output_format.get("type") != "json_schema"
        or output_format.get("name") != "r52_plan"
        or output_format.get("strict") is not True
        or not isinstance(output_format.get("schema"), dict)
        or set(output_format) != {"type", "name", "strict", "schema"}
    ):
        return 400, "output_format_invalid"
    return None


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

    def read_body(self) -> bytes | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BODY:
                return None
            return self.rfile.read(length)
        except Exception:
            return None

    def read_json(self) -> dict[str, Any] | None:
        try:
            raw = self.read_body()
            value = json.loads(raw) if raw is not None else None
            return value if isinstance(value, dict) else None
        except Exception:
            return None

    def send_html(self, status: int, document: str) -> None:
        body = document.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/self-test":
            self.send_html(200, """<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>R52 Gateway self-test</title><body><main><h1>Robo-AI52 Gateway self-test</h1><p>Runs one short, non-stored model request using the configured key.</p><form method=\"post\" action=\"/self-test\"><label>Gateway pairing code <input type=\"password\" name=\"pairing_code\" required autocomplete=\"off\"></label><button type=\"submit\">Run one model test</button></form><p>The code is sent over HTTPS and is not included in the response or application logs.</p></main></body></html>""")
            return
        if path == "/health":
            self.send_json(200, {"status": "alive"})
            return
        if path == "/ready":
            status = 200 if ready() else 503
            self.send_json(status, {"ready": ready(), "configured": configured()})
            return
        self.send_json(404, {"error": "not_found"})

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path == "/self-test":
            self.run_self_test()
            return
        if path == "/v1/r52/session":
            self.create_session()
            return
        if path == "/v1/r52/responses":
            self.proxy_responses()
            return
        self.send_json(404, {"error": "not_found"})

    def run_self_test(self) -> None:
        if not ready():
            self.send_json(503, {"ok": False, "category": "gateway_not_ready"})
            return
        client_ip = self.client_address[0] or "unknown"
        if not rate_allowed("self-test:" + client_ip, 3):
            self.send_json(429, {"ok": False, "category": "rate_limited"})
            return
        raw = self.read_body()
        if raw is None:
            self.send_json(400, {"ok": False, "category": "invalid_request"})
            return
        try:
            form = parse_qs(raw.decode("utf-8"), keep_blank_values=True, max_num_fields=4)
            supplied = form.get("pairing_code", [""])[0]
        except Exception:
            self.send_json(400, {"ok": False, "category": "invalid_request"})
            return
        expected = os.environ["R52_PAIRING_CODE"]
        if not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
            self.send_json(401, {"ok": False, "category": "invalid_pairing"})
            return

        model = sorted(allowed_models())[0]
        request_body = {
            "model": model,
            "input": "Reply with exactly this text and nothing else: R52_GATEWAY_OK",
            "max_output_tokens": 24,
            "store": False,
        }
        upstream = urllib.request.Request(
            "https://api.openai.com/v1/responses",
            data=json_bytes(request_body),
            headers={
                "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        started = time.monotonic()
        try:
            with urllib.request.urlopen(upstream, timeout=30) as response:
                payload = response.read(32 * 1024 + 1)
                elapsed_ms = int((time.monotonic() - started) * 1000)
                if len(payload) > 32 * 1024:
                    self.send_json(502, {"ok": False, "category": "upstream_response_too_large", "model": model, "latency_ms": elapsed_ms})
                    return
                result = json.loads(payload)
                output_text = result.get("output_text", "")
                if not output_text:
                    fragments = []
                    for item in result.get("output", []):
                        for part in item.get("content", []):
                            if part.get("type") == "output_text":
                                fragments.append(str(part.get("text", "")))
                    output_text = "".join(fragments)
                passed = "R52_GATEWAY_OK" in output_text
                usage_summary = summarize_usage(model, result.get("usage"))
                self.send_json(200 if passed else 502, {
                    "ok": passed,
                    "category": "model_response_verified" if passed else "unexpected_model_output",
                    "model": model,
                    "latency_ms": elapsed_ms,
                    "response_check": "passed" if passed else "failed",
                    "usage": usage_summary,
                })
        except urllib.error.HTTPError as error:
            elapsed_ms = int((time.monotonic() - started) * 1000)
            categories = {401: "openai_authentication_failed", 403: "openai_permission_or_model_rejected", 404: "openai_model_not_found", 429: "openai_rate_limit_or_quota", 400: "openai_request_rejected"}
            self.send_json(502, {"ok": False, "category": categories.get(error.code, "openai_provider_error"), "upstream_status": error.code, "model": model, "latency_ms": elapsed_ms})
        except Exception:
            elapsed_ms = int((time.monotonic() - started) * 1000)
            self.send_json(502, {"ok": False, "category": "openai_provider_unavailable", "model": model, "latency_ms": elapsed_ms})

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
        validation_error = validate_response_request(body)
        if validation_error is not None:
            status, category = validation_error
            self.send_json(status, {"error": category})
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
