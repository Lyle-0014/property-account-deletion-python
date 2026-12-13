from src.account_deletion import AccountDeletionRequest, InspectionReminder, MaintenanceRequest, TenantDocument, delete_account


class RecordingClient:
    def __init__(self):
        self.calls = []

    def revoke_session(self, session_id, idempotency_key):
        self.calls.append(("session", session_id, idempotency_key))
        return {"ok": True}

    def revoke_account_key(self, key_id):
        self.calls.append(("key", key_id))
        return {"ok": True}


def test_deletion_revokes_all_sessions_before_account_key():
    client = RecordingClient()
    request = AccountDeletionRequest("tenant-42", ("s-1", "s-2"), "key-42",
        (MaintenanceRequest("m-1", "leak"),), (TenantDocument("d-1", "lease"),),
        (InspectionReminder("i-1", "2026-11-01"),))
    result = delete_account(request, client)
    assert result.deleted is True
    assert result.sessions_revoked == 2
    assert result.key_revoked is True
    assert result.records_held == 3
    assert [call[0] for call in client.calls] == ["session", "session", "key"]
