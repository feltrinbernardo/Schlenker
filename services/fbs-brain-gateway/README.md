# FBS Brain MCP Gateway

This service is the only public ingress intended for Codex. It has no generic
proxy route and exposes only the eight typed `/mcp/v1/` operations used by the
local Brain MCP facade, plus an unauthenticated `/healthz` liveness check.
FastAPI documentation and OpenAPI routes are disabled.

The gateway forwards the individual bearer credential to the private Brain API,
where project, actor, scopes, expiry, and revocation are resolved. It never
holds or forwards the general service key or the Mem0 key. A bounded in-process
rate limiter covers both credential fingerprints and source addresses; deploy a
single replica for the pilot. A shared external limiter is required before
horizontal scaling.

Required runtime variable:

```text
BRAIN_INTERNAL_BASE_URL=http://<private-api-service>.railway.internal:<port>
```

Optional pilot settings are `BRAIN_GATEWAY_RATE_LIMIT` (default 60) and
`BRAIN_GATEWAY_RATE_WINDOW_SECONDS` (default 60). The internal URL accepts HTTPS,
Railway-private HTTP, or loopback HTTP only and cannot contain credentials,
query parameters, or fragments.

Railway must publish a domain only for this gateway service. The private API and
PostgreSQL services must retain no public domain or TCP proxy. Configure the
health check as `/healthz` (declared in `railway.toml`); do not expose or proxy the private API health,
administrative, `/v1/`, or documentation routes.

Local tests:

```text
python -m pip install -r requirements-dev.txt
PYTHONPATH=src python -m unittest discover -s tests -v
```
