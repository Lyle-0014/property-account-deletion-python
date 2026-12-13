from __future__ import annotations

import argparse

from src.account_deletion import AccountDeletionRequest, InspectionReminder, MaintenanceRequest, TenantDocument, delete_account
from src.infrai_client import InfraiClient


def main() -> None:
    parser = argparse.ArgumentParser(description="Revoke a property account before local deletion")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--user-id", default="tenant-42")
    parser.add_argument("--key-id", default="key-42")
    parser.add_argument("--session-id", action="append", default=["session-42"])
    args = parser.parse_args()
    request = AccountDeletionRequest(args.user_id, tuple(args.session_id), args.key_id,
        (MaintenanceRequest("maint-7", "Boiler inspection"),),
        (TenantDocument("doc-7", "Lease"),),
        (InspectionReminder("inspect-7", "2026-11-01"),))
    if args.live:
        result = delete_account(request, InfraiClient())
    else:
        class Preview:
            def revoke_session(self, session_id: str, idempotency_key: str) -> dict:
                return {"ok": True, "data": {"session_id": session_id}}
            def revoke_account_key(self, key_id: str) -> dict:
                return {"ok": True, "data": {"key_id": key_id}}
        result = delete_account(request, Preview())
    print(f"deleted={result.deleted} sessions_revoked={result.sessions_revoked} key_revoked={result.key_revoked} records_held={result.records_held}")


if __name__ == "__main__":
    main()
