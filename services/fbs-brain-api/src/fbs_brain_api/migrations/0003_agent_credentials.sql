-- Revocable identities for the restricted MCP boundary.

CREATE TABLE IF NOT EXISTS agent_credentials (
    id TEXT PRIMARY KEY,
    token_sha256 TEXT NOT NULL UNIQUE,
    project_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    label TEXT NOT NULL,
    scopes_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS agent_credentials_project
    ON agent_credentials(project_id, revoked_at, created_at);
