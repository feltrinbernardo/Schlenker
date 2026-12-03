"""Explicit, curated delivery of ledger checkpoints to semantic-memory providers."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class MemoryDeliveryError(RuntimeError):
    """A provider rejected or could not accept a curated memory delivery."""


class MemoryProvider(Protocol):
    def deliver(self, payload: dict[str, object]) -> str | None:
        """Deliver an approved payload and return the provider receipt when available."""


@dataclass(frozen=True)
class DisabledMemoryProvider:
    def deliver(self, payload: dict[str, object]) -> str | None:
        del payload
        raise MemoryDeliveryError("Semantic-memory delivery is disabled")


@dataclass(frozen=True)
class Mem0Provider:
    api_key: str
    endpoint: str = "https://api.mem0.ai/v3/memories/add/"

    def deliver(self, payload: dict[str, object]) -> str | None:
        content = self._content(payload)
        project_id = str(payload["project_id"])
        body = {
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
        request = Request(
            self.endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Token {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=15) as response:
                if not 200 <= response.status < 300:
                    raise MemoryDeliveryError("Mem0 did not accept the delivery")
                response_body = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            raise MemoryDeliveryError(f"Mem0 returned HTTP {error.code}") from error
        except (URLError, TimeoutError) as error:
            raise MemoryDeliveryError("Mem0 is unavailable") from error

        results = response_body.get("results", [])
        if results and isinstance(results[0], dict):
            result_id = results[0].get("id")
            return str(result_id) if result_id else None
        return None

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
