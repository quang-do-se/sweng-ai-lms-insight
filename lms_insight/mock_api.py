"""Independent read-only fake HTTP services, all scoped in the tool/API layer."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from .mock_data import AT_LOGS, CANVAS, DEMO_SCOPES, ODIN

app = FastAPI(title="LMS Insight Mock Services", version="0.1.0")

ID = Annotated[str, Query(min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")]


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def require_scope(
    section_id: ID,
    x_demo_admin: Annotated[str | None, Header(alias="X-Demo-Admin")] = None,
) -> str:
    """Enforces section scopes at every read endpoint, NOT in the LLM/UI."""
    if x_demo_admin not in DEMO_SCOPES:
        raise HTTPException(status_code=401, detail="Unknown demo admin; missing authenticated identity")
    if section_id not in DEMO_SCOPES[x_demo_admin]:
        raise HTTPException(status_code=403, detail="Not authorized to investigate this section")
    return x_demo_admin


@app.get("/health")
def health() -> dict:
    return {"service": "lms-insight-mock-api", "status": "ok"}


@app.get("/api/canvas/enrollments")
def canvas_enrollment(student_id: ID, section_id: ID, _: str = Depends(require_scope)) -> dict:
    record = CANVAS.get((student_id, section_id))
    return {
        "source": "Canvas",
        "found": record is not None,
        "enrollment": record,
        "observed_at": now_utc(),
    }


@app.get("/api/at/enrollment-logs")
def at_enrollment_logs(student_id: ID, section_id: ID, _: str = Depends(require_scope)) -> dict:
    events = [x for x in AT_LOGS if x["student_id"] == student_id and x["section_id"] == section_id]
    return {
        "source": "AT lms_enrollment_logs",
        "events": sorted(events, key=lambda x: x["occurred_at"]),
        "observed_at": now_utc(),
    }


@app.get("/api/odin/enrollment")
def odin_enrollment(student_id: ID, section_id: ID, _: str = Depends(require_scope)) -> dict:
    if (student_id, section_id) == ("stu-1005", "sec-103"):
        raise HTTPException(status_code=503, detail="Simulated ODIN timeout/unavailable")
    record = ODIN.get((student_id, section_id))
    return {
        "source": "ODIN",
        "found": record is not None,
        "record": record,
        "observed_at": now_utc(),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001, log_level="info")
