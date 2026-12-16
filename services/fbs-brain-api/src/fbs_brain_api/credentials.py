"""Administrative credential lifecycle for the MCP boundary.

Run this only inside the Brain service environment. It is deliberately not an
HTTP or MCP capability.
"""

from __future__ import annotations

import argparse
import json

from .agent_access import ALL_MCP_SCOPES, register_agent_credential
from .app import _create_ledger


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage FBS Brain agent credentials")
    subparsers = parser.add_subparsers(dest="operation", required=True)

    register = subparsers.add_parser("register")
    register.add_argument("--credential-id", required=True)
    register.add_argument("--token-sha256", required=True)
    register.add_argument("--project", required=True)
    register.add_argument("--actor", required=True)
    register.add_argument("--label", required=True)
    register.add_argument("--scope", action="append", choices=sorted(ALL_MCP_SCOPES))
    register.add_argument("--expires-at", required=True)

    revoke = subparsers.add_parser("revoke")
    revoke.add_argument("credential_id")
    revoke.add_argument("--actor", required=True)

    args = parser.parse_args()
    ledger = _create_ledger()
    ledger.bootstrap()

    if args.operation == "register":
        scopes = frozenset(args.scope or ALL_MCP_SCOPES)
        record = register_agent_credential(
            ledger,
            credential_id=args.credential_id,
            token_sha256=args.token_sha256,
            project_id=args.project,
            actor_id=args.actor,
            label=args.label,
            scopes=scopes,
            expires_at=args.expires_at,
        )
        print(
            json.dumps(
                {
                    "credential_id": record["id"],
                    "project_id": record["project_id"],
                    "actor_id": record["actor_id"],
                }
            )
        )
        return 0

    ledger.revoke_agent_credential(args.credential_id, args.actor)
    print(json.dumps({"credential_id": args.credential_id, "revoked": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
