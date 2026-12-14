"""Explicit, curated delivery of ledger checkpoints to semantic-memory providers."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class MemoryDeliveryError(RuntimeError):
    """A provider rejected or could not accept a curated memory delivery."""

    def __init__(self, message: str, *, retry_safe: bool = False) -> None:
        super().__init__(message)
        self.retry_safe = retry_safe


class MemoryProvider(Protocol):
    def deliver(self, payload: dict[str, object]) -> str | None:
        """Deliver an approved payload and return the provider receipt when available."""

    def search(self, project_id: str, query: str, limit: int) -> list[dict[str, object]]:
        """Return advisory candidates; callers must reconcile with the ledger."""


@dataclass(frozen=True)
class DisabledMemoryProvider:
    def deliver(self, payload: dict[str, object]) -> str | None:
        del payload
        raise MemoryDeliveryError("Semantic-memory delivery is disabled", retry_safe=True)

    def search(self, project_id: str, query: str, limit: int) -> list[dict[str, object]]:
        raise MemoryDeliveryError("Semantic-memory search is disabled", retry_safe=True)


@dataclass(frozen=True)
class Mem0Provider:
    api_key: str = field(repr=False)
    endpoint: str = "https://api.mem0.ai/v3/memories/add/"
    search_endpoint: str = "https://api.mem0.ai/v3/memories/search/"

    def deliver(self, payload: dict[str, object]) -> str | None:
        content = self._content(payload)
        project_id = str(payload["project_id"])
        body = {
            "infer": False,
            "messages": [{"role": "user", "content": content}],
            "user_id": f"fbs-project:{project_id}",
            "agent_id": "fbs-brain-api",
            "metadata": {
                "canonical_checkpoint_id": str(payload["canonical_checkpoint_id"]),
                "task_id": str(payload["task_id"]),
                "project_id": project_id,
                "source": "fbs-brain-curated-outbox",
            },
        }
        response_body = self._post(self.endpoint, body)
        if response_body.get("status") in ("PENDING", "RUNNING", "FAILED"):
            raise MemoryDeliveryError("Mem0 has not confirmed synchronous storage; reconcile before retrying")
        results = response_body.get("results")
        if isinstance(results, list) and len(results) == 1 and isinstance(results[0], dict):
            result_id = results[0].get("id")
            if isinstance(result_id, str) and result_id.strip():
                return result_id
        raise MemoryDeliveryError("Mem0 did not return a valid storage receipt; reconcile before retrying")

    def search(self, project_id: str, query: str, limit: int) -> list[dict[str, object]]:
        body = {
            "query": query,
            "filters": {"user_id": f"fbs-project:{project_id}"},
            "top_k": limit,
        }
        response = self._post(self.search_endpoint, body)
        results = response.get("results")
        if not isinstance(results, list):
            raise MemoryDeliveryError("Mem0 returned an invalid search response")
        return [item for item in results[:limit] if isinstance(item, dict)]

    def _post(self, endpoint: str, body: dict[str, object]) -> dict[str, object]:
        request = Request(
            endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Token {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=15) as response:
                if not 200 <= response.status < 300:
                    raise MemoryDeliveryError("Mem0 did not accept the delivery")
                response_body = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            raise MemoryDeliveryError(
                f"Mem0 returned HTTP {error.code}",
                retry_safe=error.code in (400, 401, 403, 404, 422, 429),
            ) from error
        except (URLError, TimeoutError, OSError) as error:
            raise MemoryDeliveryError("Mem0 is unavailable") from error
        except (ValueError, UnicodeError) as error:
            raise MemoryDeliveryError("Mem0 returned an invalid JSON response") from error
        if not isinstance(response_body, dict):
            raise MemoryDeliveryError("Mem0 returned an invalid response")
        return response_body

    @staticmethod
    def _content(payload: dict[str, object]) -> str:
        """Send only curated ledger material, never evidence or original conversation text."""
        lines = [
            f"Project: {payload['project_id']}",
            f"Task: {payload['task_title']}",
            f"Checkpoint: {payload['summary']}",
        ]
        if payload.get("blocker"):
            lines.append(f"Blocker: {payload['blocker']}")
        lines.append(f"Next action: {payload['next_action']}")
        return "\n".join(lines)
