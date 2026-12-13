"""Domain decision for a GDPR account cutover."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class MaintenanceRequest:
    request_id: str
    summary: str


@dataclass(frozen=True)
class TenantDocument:
    document_id: str
    title: str


@dataclass(frozen=True)
class InspectionReminder:
    reminder_id: str
    due_date: str


@dataclass(frozen=True)
class AccountDeletionRequest:
    user_id: str
    session_ids: tuple[str, ...]
    account_key_id: str
    maintenance_requests: tuple[MaintenanceRequest, ...]
    tenant_documents: tuple[TenantDocument, ...]
    inspection_reminders: tuple[InspectionReminder, ...]


class Revoker(Protocol):
    def revoke_session(self, session_id: str, idempotency_key: str) -> dict: ...
    def revoke_account_key(self, key_id: str) -> dict: ...


@dataclass(frozen=True)
class DeletionResult:
    user_id: str
    deleted: bool
    sessions_revoked: int
    key_revoked: bool
    records_held: int


def delete_account(request: AccountDeletionRequest, client: Revoker) -> DeletionResult:
    if not request.user_id or not request.account_key_id:
        raise ValueError("user_id and account_key_id are required")
    for session_id in request.session_ids:
        client.revoke_session(session_id, f"gdpr-delete:{request.user_id}:{session_id}")
    client.revoke_account_key(request.account_key_id)
    held = len(request.maintenance_requests) + len(request.tenant_documents) + len(request.inspection_reminders)
    return DeletionResult(request.user_id, True, len(request.session_ids), True, held)
