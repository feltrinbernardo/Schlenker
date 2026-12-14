"""Revocable agent identity and project authorization for the MCP boundary."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from hmac import compare_digest
from typing import Protocol
from uuid import uuid4


class AgentAccessError(PermissionError):
    """Raised when a device credential is invalid, revoked, expired, or underscoped."""


class CredentialLedger(Protocol):
    def create_agent_credential(self, **values: object) -> dict[str, object]: ...

    def get_agent_credential(self, credential_id: str) -> dict[str, object]: ...


@dataclass(frozen=True)
class AgentIdentity:
    credential_id: str
    project_id: str
    actor_id: str
    label: str
    scopes: frozenset[str]


ALL_MCP_SCOPES = frozenset(
    {
        "tasks:read",
        "tasks:write",
        "checkpoints:write",
        "memory:read",
        "memory:deliver",
    }
)

TOKEN_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


def _token_sha256(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _validated_expiry(expires_at: str | None, *, required: bool = False) -> str | None:
    if not expires_at:
        if required:
            raise ValueError("Credential expiry is required")
        return None
    try:
        expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("Credential expiry must be a valid ISO-8601 timestamp") from error
    if expiry.tzinfo is None or expiry.utcoffset() is None:
        raise ValueError("Credential expiry must include a timezone")
    if expiry <= datetime.now(UTC):
        raise ValueError("Credential expiry must be in the future")
    return expiry.isoformat()


def register_agent_credential(
    ledger: CredentialLedger,
    *,
    credential_id: str,
    token_sha256: str,
    project_id: str,
    actor_id: str,
    label: str,
    scopes: frozenset[str],
    expires_at: str,
) -> dict[str, object]:
    """Register a locally generated secret by hash; the server never sees the token."""

    for name, value in (
        ("credential_id", credential_id),
        ("project_id", project_id),
        ("actor_id", actor_id),
        ("label", label),
    ):
        if not value or value != value.strip():
            raise ValueError(f"{name} must be nonblank and trimmed")
    if not TOKEN_SHA256_PATTERN.fullmatch(token_sha256):
        raise ValueError("token_sha256 must be a lowercase SHA-256 digest")
    unknown = scopes - ALL_MCP_SCOPES
    if unknown or not scopes:
        raise ValueError("Credential scopes must be a nonempty subset of MCP scopes")
    return ledger.create_agent_credential(
        credential_id=credential_id,
        token_sha256=token_sha256,
        project_id=project_id,
        actor_id=actor_id,
        label=label,
        scopes=sorted(scopes),
        expires_at=_validated_expiry(expires_at, required=True),
    )


def issue_agent_credential(
    ledger: CredentialLedger,
    *,
    project_id: str,
    actor_id: str,
    label: str,
    scopes: frozenset[str] = ALL_MCP_SCOPES,
    expires_at: str | None = None,
) -> tuple[dict[str, object], str]:
    """Create one high-entropy credential and return its secret exactly once."""

    credential_id = str(uuid4())
    token = f"{credential_id}.{secrets.token_urlsafe(32)}"
    if expires_at is None:
        unknown = scopes - ALL_MCP_SCOPES
        if unknown or not scopes:
            raise ValueError("Credential scopes must be a nonempty subset of MCP scopes")
        record = ledger.create_agent_credential(
            credential_id=credential_id,
            token_sha256=_token_sha256(token),
            project_id=project_id,
            actor_id=actor_id,
            label=label,
            scopes=sorted(scopes),
            expires_at=None,
        )
        return record, token
    record = register_agent_credential(
        ledger,
        credential_id=credential_id,
        token_sha256=_token_sha256(token),
        project_id=project_id,
        actor_id=actor_id,
        label=label,
        scopes=scopes,
        expires_at=expires_at,
    )
    return record, token


def authenticate_agent_token(ledger: CredentialLedger, token: str) -> AgentIdentity:
    """Resolve a bearer token to a fixed project/actor identity."""

    credential_id, separator, secret = token.partition(".")
    if not separator or not credential_id or not secret:
        raise AgentAccessError("Valid agent authentication is required")
    try:
        record = ledger.get_agent_credential(credential_id)
    except LookupError as error:
        raise AgentAccessError("Valid agent authentication is required") from error
    expected_hash = str(record.get("token_sha256", ""))
    if not expected_hash or not compare_digest(_token_sha256(token), expected_hash):
        raise AgentAccessError("Valid agent authentication is required")
    if record.get("revoked_at"):
        raise AgentAccessError("Agent credential is revoked")
    expires_at = record.get("expires_at")
    if expires_at:
        try:
            expiry = datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))
        except ValueError as error:
            raise AgentAccessError("Agent credential has invalid expiry data") from error
        if expiry.tzinfo is None:
            raise AgentAccessError("Agent credential has invalid expiry data")
        if expiry <= datetime.now(UTC):
            raise AgentAccessError("Agent credential is expired")
    raw_scopes = record.get("scopes")
    if not isinstance(raw_scopes, list) or not all(isinstance(item, str) for item in raw_scopes):
        raise AgentAccessError("Agent credential has invalid scope data")
    return AgentIdentity(
        credential_id=credential_id,
        project_id=str(record["project_id"]),
        actor_id=str(record["actor_id"]),
        label=str(record["label"]),
        scopes=frozenset(raw_scopes),
    )


def require_scope(identity: AgentIdentity, scope: str) -> None:
    if scope not in identity.scopes:
        raise AgentAccessError("Agent credential does not permit this operation")


def outbox_review_digest(item: dict[str, object]) -> str:
    """Bind explicit approval to the exact immutable outbox item the caller reviewed."""

    reviewed = {
        "id": item.get("id"),
        "checkpoint_id": item.get("checkpoint_id"),
        "project_id": item.get("project_id"),
        "task_id": item.get("task_id"),
        "state": item.get("state"),
        "payload": item.get("payload"),
    }
    canonical = json.dumps(reviewed, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
