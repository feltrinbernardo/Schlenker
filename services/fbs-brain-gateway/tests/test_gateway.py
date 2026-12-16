from __future__ import annotations

import json
import os
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from fbs_brain_gateway.app import GatewaySettings, create_app


class GatewayTests(unittest.TestCase):
    def setUp(self) -> None:
        self.calls: list[httpx.Request] = []

        def upstream(request: httpx.Request) -> httpx.Response:
            self.calls.append(request)
            return httpx.Response(200, json={"method": request.method, "path": request.url.path})

        app = create_app(
            GatewaySettings("http://brain.railway.internal:8080", 30, 60),
            transport=httpx.MockTransport(upstream),
        )
        self.client = self.enterContext(TestClient(app))
        self.headers = {"Authorization": "Bearer credential-id.synthetic-secret"}

    def test_only_explicit_routes_and_methods_are_exposed(self) -> None:
        allowed = (
            ("POST", "/mcp/v1/tasks", {"title": "Synthetic task", "objective": "Gateway test"}),
            ("GET", "/mcp/v1/tasks", None),
            ("GET", "/mcp/v1/tasks/task-1", None),
            ("POST", "/mcp/v1/tasks/task-1/work-items", {"title": "Synthetic work"}),
            ("POST", "/mcp/v1/tasks/task-1/checkpoints", {"summary": "Synthetic checkpoint", "next_action": "Continue synthetic validation", "status": "in_progress"}),
            ("GET", "/mcp/v1/memory/outbox", None),
            ("POST", "/mcp/v1/memory/outbox/outbox-1/deliver", {"review_digest": "a" * 64}),
            ("POST", "/mcp/v1/memory/search", {"query": "synthetic"}),
        )
        for method, path, payload in allowed:
            response = self.client.request(method, path, headers=self.headers, json=payload)
            self.assertEqual(200, response.status_code, (method, path, response.text))

        call_count = len(self.calls)
        for method, path in (
            ("GET", "/v1/tasks"),
            ("GET", "/admin/credentials"),
            ("GET", "/openapi.json"),
            ("GET", "/docs"),
            ("POST", "/mcp/v1/proxy"),
            ("DELETE", "/mcp/v1/tasks/task-1"),
            ("GET", "/mcp/v1/tasks/%2e%2e%2fv1%2ftasks"),
        ):
            self.assertIn(
                self.client.request(method, path, headers=self.headers).status_code,
                {404, 405},
            )
        self.assertEqual(call_count, len(self.calls))

    def test_auth_schema_and_forwarded_headers_are_restricted(self) -> None:
        self.assertEqual(401, self.client.get("/mcp/v1/tasks").status_code)
        self.assertEqual(401, self.client.get("/mcp/v1/tasks", headers={"Authorization": "Bearer invalid token"}).status_code)
        rejected = self.client.post(
            "/mcp/v1/tasks",
            headers=self.headers,
            json={"title": "Synthetic task", "objective": "Verify schema", "project_id": "forged"},
        )
        self.assertEqual(422, rejected.status_code)
        self.assertEqual([], self.calls)

        response = self.client.post(
            "/mcp/v1/tasks",
            headers={**self.headers, "Cookie": "must-not-forward", "X-Brain-Service-Key": "must-not-forward"},
            json={"title": "Synthetic task", "objective": "Verify fixed schema"},
        )
        self.assertEqual(200, response.status_code)
        forwarded = self.calls[-1]
        self.assertEqual("Bearer credential-id.synthetic-secret", forwarded.headers["Authorization"])
        self.assertEqual({"title": "Synthetic task", "objective": "Verify fixed schema"}, json.loads(forwarded.content))
        self.assertNotIn("cookie", forwarded.headers)
        self.assertNotIn("x-brain-service-key", forwarded.headers)

    def test_upstream_auth_is_preserved_and_server_failure_is_redacted(self) -> None:
        def upstream(request: httpx.Request) -> httpx.Response:
            if "invalid" in request.headers["Authorization"]:
                return httpx.Response(401, json={"detail": "Valid agent authentication is required"})
            return httpx.Response(500, text="internal secret detail")

        app = create_app(GatewaySettings("http://brain.railway.internal", 20, 60), transport=httpx.MockTransport(upstream))
        with TestClient(app) as client:
            invalid = client.get("/mcp/v1/tasks", headers={"Authorization": "Bearer credential.invalid"})
            self.assertEqual(401, invalid.status_code)
            failed = client.get("/mcp/v1/tasks", headers=self.headers)
            self.assertEqual(502, failed.status_code)
            self.assertNotIn("internal secret detail", failed.text)

    def test_rate_limit_is_enforced_without_exposing_token(self) -> None:
        app = create_app(
            GatewaySettings("http://brain.railway.internal", 2, 60),
            transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"items": []})),
        )
        with TestClient(app) as client:
            self.assertEqual(200, client.get("/mcp/v1/tasks", headers=self.headers).status_code)
            self.assertEqual(200, client.get("/mcp/v1/tasks", headers=self.headers).status_code)
            limited = client.get("/mcp/v1/tasks", headers=self.headers)
            self.assertEqual(429, limited.status_code)
            self.assertEqual("60", limited.headers["Retry-After"])
            self.assertNotIn("synthetic-secret", limited.text)

    def test_internal_url_validation(self) -> None:
        for value in (
            "http://example.com",
            "http://user:secret@brain.railway.internal",
            "https://example.com?target=other",
        ):
            with self.subTest(value=value), patch.dict(os.environ, {"BRAIN_INTERNAL_BASE_URL": value}, clear=True):
                with self.assertRaises(RuntimeError):
                    GatewaySettings.from_environment()


if __name__ == "__main__":
    unittest.main()
