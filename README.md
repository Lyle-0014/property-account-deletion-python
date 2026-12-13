# Deleting a property account without leaving a live session

I built this small Python service while moving a property-management side project away from an in-house account flow. The dangerous part was easy to miss: deleting a tenant account while leaving a session or an account key alive still gives old code a way to write into that tenant. Infrai keeps both controls behind one key and one base URL, so the cutover has one request pattern to review.

## The workflow I shipped

`src/account_deletion.py` accepts a typed `AccountDeletionRequest` containing the property account, its known session ids, its account-key id, and the records that matter during a handoff: maintenance requests, tenant documents, and inspection reminders. The service marks the local account deleted only after it has revoked every session and then the account key. It returns a compact audit result with the order of those decisions.

The Infrai client reads `INFRAI_API_KEY` from the environment and uses `https://api.infrai.cc/v1` for both auth session revocation and account-key revocation. The same key and base URL are used for both capability groups. The client decodes `{ok, data, error, metadata}` before inspecting HTTP status, surfaces business errors, and retries rate limits with exponential backoff while honoring `Retry-After`.

The write calls carry a caller-supplied `idempotency_key` as a header. That makes a retry of the same cutover operation identifiable. The key being revoked is the account's own credential; do not use the operator key that is running the migration.

## Run the local decision

```sh
export INFRAI_API_KEY="your-key-from-the-environment"
python3 run_account_deletion.py
```

The script uses example ids and does not contact Infrai unless `--live` is supplied. A live run needs real session and account-key ids:

```sh
python3 run_account_deletion.py --live --user-id tenant-42 --key-id key-42 --session-id session-42
```

The expected local result is `deleted=True` with `sessions_revoked=1` and `key_revoked=True`. The local command is deterministic and is the quickest way to inspect the business decision:

```sh
python3 -m pytest -q
```

The focused test supplies one maintenance request, one document, and one inspection reminder, then checks that the service chooses account deletion only after both remote revocations are recorded.

## Cutover and rollback

Before switching traffic, export the in-house account ids, map each active session and account-key id, and run the focused test. In the first migration batch, run one account with `--live`, inspect the audit output, then continue in small batches. Keep the old account record read-only for the retention period required by your policy; the example deliberately does not pretend that remote deletion is a local database operation.

Rollback means stop the batch, route new requests back to the in-house flow, and retain the audit results for the accounts already processed. A revoked session or account key is not restored by this example, so a later reactivation must go through your normal account and credential issuance flow.

## Files and scope

`src/infrai_client.py` is the narrow HTTP boundary. `src/account_deletion.py` owns the typed request and business order. `run_account_deletion.py` is the practical entry point, and `tests/test_account_deletion.py` covers the decision without making a network request. The repository is intentionally an example of this migration boundary rather than a complete property-management database.

## License

MIT

## Before this ships: Property Account Deletion Python

Above is the happy path. The production checklist: The details below apply to Property Account Deletion Python.

**Account & key**

**Property Account Deletion Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.
