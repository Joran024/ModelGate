# ModelGate

A compact AI API gateway built with **FastAPI, PostgreSQL, Redis, HTTPX and Server-Sent Events**.

## What the code actually implements

- One chat API over a provider abstraction.
- OpenAI-compatible HTTP providers configured through environment variables.
- A local mock-provider pair when no external provider is configured, so the project is testable without paid APIs.
- Ordered provider fallback for non-streaming requests.
- SSE streaming endpoint.
- HTTP timeouts, one retry per configured provider, and provider error translation.
- Redis-backed rate limiting.
- Redis response caching for non-streaming requests.
- PostgreSQL request/usage logs for completed and failed regular or streaming calls.
- API-key authentication.
- Docker Compose for API, PostgreSQL and Redis.
- Pytest and GitHub Actions CI.

## Run locally without an AI account

```bash
cp .env.example .env
docker compose up --build
```

Swagger: `http://localhost:8030/docs`
Use `X-Api-Key: modelgate-local-key`.

By default, the mock providers echo the final message. To use real OpenAI-compatible services, set `PROVIDER_A_BASE_URL`, `PROVIDER_A_API_KEY` and `PROVIDER_A_MODEL` (and optionally the B equivalents).

## Important design note

The regular `/api/chat` path performs provider fallback and writes usage logs. The streaming endpoint streams from the first routed provider; it does not currently replay a partially failed stream through a fallback provider. The README states this explicitly so the portfolio claims match the implementation.
