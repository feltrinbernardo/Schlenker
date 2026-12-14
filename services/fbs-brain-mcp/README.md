# FBS Brain MCP facade

This directory contains the narrow local stdio MCP server used by Codex. It
exposes only typed task, checkpoint, approved-context, and reviewed-memory
operations. It does not expose SQL, shell, arbitrary URLs, raw Mem0 access, or
free `project_id`/`actor_id` inputs.

## Trust boundary

```text
Codex Desktop
  -> local stdio MCP facade
     -> revocable device token from Windows Credential Manager
        -> dedicated HTTPS gateway with explicit routes and rate limit
           -> private Brain MCP boundary
              -> fixed actor/project/scopes from the credential record
                 -> canonical ledger and server-side Mem0 adapter
```

The Brain API service key and Mem0 key remain server-side. The device token is
stored under `FBS-Brain-MCP/Schlenker/Codex-Laptop` in Windows Credential
Manager by default. Environment-token loading is disabled unless
`FBS_BRAIN_MCP_ALLOW_ENV_TOKEN=1`; that switch exists only for automated tests.

The gateway URL must be HTTPS. Loopback HTTP is accepted only for local tests.
No URL is accepted through an MCP tool call.

## Tools

- `brain_create_task`
- `brain_list_tasks`
- `brain_get_task`
- `brain_create_subtask`
- `brain_record_checkpoint`
- `brain_search_context`
- `brain_inspect_memory_queue`
- `brain_deliver_reviewed_memory`

Memory delivery requires the `review_digest` returned by a current queue
inspection. A changed item is rejected and must be reviewed again. Ambiguous
provider results remain quarantined by the Brain API and are not retried by the
facade.

## Local validation

```powershell
$python = '<Codex bundled Python path>'
& $python -m unittest discover -s services/fbs-brain-mcp/tests -v
```

API integration tests live in `services/fbs-brain-api/tests/test_mcp_access.py`.

## Runtime configuration

Set only non-secret values in the Codex MCP configuration:

```toml
[mcp_servers.fbs-brain]
command = "cmd.exe"
args = ["/d", "/c", "C:\\www\\Schlenker\\scripts\\start-fbs-brain-mcp.cmd"]

[mcp_servers.fbs-brain.env]
FBS_BRAIN_MCP_BASE_URL = "https://<authorized-gateway>"
FBS_BRAIN_MCP_CREDENTIAL_TARGET = "FBS-Brain-MCP/Schlenker/Codex-Laptop"
```

Do not add the token to TOML. Generate it locally and write it directly to
Windows Credential Manager:

```powershell
<python> services/fbs-brain-mcp/credential_store.py provision
```

This prints only the credential ID and SHA-256 registration metadata, never the
token. Register those non-secret values through the protected server-side CLI:

```text
python -m fbs_brain_api.credentials register \
  --credential-id <id> --token-sha256 <sha256> \
  --project schlenker --actor codex-laptop --label <label> \
  --expires-at <future-ISO-8601-with-timezone>
```

If registration fails, delete the local credential before retrying. Do not
replace an existing target until its server-side credential has been revoked.

Restart Codex Desktop after changing MCP configuration. A successful server
start proves only that tools were registered; readiness requires an
authenticated Brain call returning the expected project task.

## Revocation and removal

1. Revoke the credential ID inside the Brain service with
   `python -m fbs_brain_api.credentials revoke <id> --actor <admin>`.
2. Remove the local token with `credential_store.py delete`.
3. Remove only `[mcp_servers.fbs-brain]` and its environment section from the
   Codex configuration, leaving all other MCP servers unchanged.

Only the dedicated gateway may receive a Railway public domain. The API and
PostgreSQL remain private and no laptop firewall change is required.
