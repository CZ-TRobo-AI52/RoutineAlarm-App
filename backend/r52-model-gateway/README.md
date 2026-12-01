# R52 Model Gateway

This service is the only component that holds the OpenAI API key. The Android app receives a short-lived, device-bound gateway token and never receives the provider key.

## Required Railway secrets

Set these as service-level secrets; never commit them or paste them into source code:

- `OPENAI_API_KEY`: OpenAI project API key.
- `R52_PAIRING_CODE`: high-entropy pairing code shared with the Android app once during device pairing.
- `R52_GATEWAY_SIGNING_SECRET`: random secret with at least 48 characters.
- `R52_ALLOWED_MODELS`: comma-separated allowlist of model IDs enabled for this gateway.

The service listens on Railway's `PORT`. Configure its root directory as `backend/r52-model-gateway`, Dockerfile as `Dockerfile`, and health check as `/health`. `/ready` reports whether all required secrets and model configuration are present.

## API

- `POST /v1/r52/session`: accepts `pairing_code` and `device_id`; returns a 15-minute JWT scoped to `responses:create`.
- `POST /v1/r52/responses`: requires that JWT; forwards a constrained Responses API request to OpenAI.
- `GET /health`: liveness only.
- `GET /ready`: configuration readiness (ignores query-string tracking parameters).
- `GET /self-test`: serves a minimal browser form for one authenticated provider check.
- `POST /self-test`: accepts the pairing code as an HTTPS form body, makes one short Responses API request with `store: false`, and returns only a pass/fail category, allowlisted model ID, and latency. It is limited to 3 attempts per client IP per minute; invalid pairing never contacts OpenAI.

The self-test selects the first model ID in sorted order from `R52_ALLOWED_MODELS`. It does not expose the API key, pairing code, upstream response body, or prompt in its result. Run it manually after deployment at `/self-test`; a successful result verifies provider authentication and a real model response.

## Safety boundary

- No arbitrary proxy destinations, shell execution, provider-key disclosure, model tools, or persistent Responses storage.
- Only allowlisted model IDs are accepted.
- Output tokens, request size, and per-device request rate are bounded.
- Pairing and model requests are rate limited.
- Request bodies and authorization headers are not logged.
- This is a model gateway, not an arbitrary-code sandbox. Code execution must use a separate disposable sandbox service with its own isolation boundary.
