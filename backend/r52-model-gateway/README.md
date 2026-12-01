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
- `GET /ready`: configuration readiness.

## Safety boundary

- No arbitrary proxy destinations, shell execution, provider-key disclosure, model tools, or persistent Responses storage.
- Only allowlisted model IDs are accepted.
- Output tokens, request size, and per-device request rate are bounded.
- Pairing and model requests are rate limited.
- Request bodies and authorization headers are not logged.
- This is a model gateway, not an arbitrary-code sandbox. Code execution must use a separate disposable sandbox service with its own isolation boundary.
