"""HTTP tool adapters. No direct fixture reads: the agent must call the API."""

from __future__ import annotations

from datetime import datetime, timezone

import httpx

ENDPOINTS = {
    "canvas": "/api/canvas/enrollments",
    "at_logs": "/api/at/enrollment-logs",
    "odin": "/api/odin/enrollment",
}


class EvidenceTools:
    def __init__(self, base_url: str = "http://127.0.0.1:8001", client: httpx.Client | None = None):
        self.base_url = base_url.rstrip("/")
        self._client = client or httpx.Client(timeout=4.0)
        self._owns_client = client is None

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def get(self, source: str, student_id: str, section_id: str, admin: str) -> dict:
        """Read one source. The API decides whether this admin may read it."""
        if source not in ENDPOINTS:
            raise ValueError(f"Unknown source: {source}")
        endpoint = ENDPOINTS[source]
        params = {"student_id": student_id, "section_id": section_id}
        record = {
            "source": source,
            "method": "GET",
            "endpoint": endpoint,
            "status_code": None,
            "ok": False,
            "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "data": None,
            "error": None,
        }
        try:
            response = self._client.get(
                f"{self.base_url}{endpoint}",
                params=params,
                headers={"X-Demo-Admin": admin},
            )
            record["status_code"] = response.status_code
            if response.is_success:
                record["ok"] = True
                record["data"] = response.json()
            else:
                try:
                    detail = response.json().get("detail", "Request failed")
                except ValueError:
                    detail = "Request failed"
                record["error"] = str(detail)
        except (httpx.HTTPError, ValueError) as exc:
            # Avoid placing auth headers, query strings, or credentials in errors.
            record["error"] = f"Source unavailable ({type(exc).__name__})"
        return record


def fetch_all(tools: EvidenceTools, student_id: str, section_id: str, admin: str) -> dict:
    observations: dict[str, dict] = {}
    for source in ENDPOINTS:
        observation = tools.get(source, student_id, section_id, admin)
        observations[source] = observation
        if observation["status_code"] in (401, 403):
            # No further tool calls or diagnostic detail when access is denied.
            break
    return observations
