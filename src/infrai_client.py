"""Small Infrai HTTP boundary for the account cutover."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    base_url = "https://api.infrai.cc/v1"

    def __init__(self, api_key: str | None = None, opener: Any = urllib.request.urlopen):
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY", "")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        self._opener = opener

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None,
                 idempotency_key: str | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        encoded = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            encoded = json.dumps(body).encode("utf-8")
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        request = urllib.request.Request(self.base_url + path, data=encoded, headers=headers, method=method)
        for attempt in range(4):
            try:
                response = self._opener(request)
                raw = response.read().decode("utf-8")
                status = getattr(response, "status", 200)
                retry_after = response.headers.get("Retry-After")
            except urllib.error.HTTPError as exc:
                raw = exc.read().decode("utf-8")
                status = exc.code
                retry_after = exc.headers.get("Retry-After")
            try:
                envelope = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise InfraiError("INVALID_RESPONSE", {"message": str(exc)}, status) from exc
            if status == 429 and attempt < 3:
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            if status >= 500:
                raise InfraiError("UPSTREAM_RESPONSE", envelope, status)
            return envelope
        raise InfraiError("RATE_LIMITED", {"status": 429}, 429)

    def revoke_session(self, session_id: str, idempotency_key: str) -> dict[str, Any]:
        return self._request("POST", f"/v1/auth/session/revoke/{session_id}", {"session_id": session_id}, idempotency_key)

    def revoke_account_key(self, key_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/account/keys/revoke/{key_id}")
