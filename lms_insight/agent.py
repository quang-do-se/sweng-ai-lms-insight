"""Read-only agent workflow: HTTP retrieval -> correlation -> optional LLM."""

from __future__ import annotations

import os
import re

from .diagnostics import diagnose, format_report
from .llm import optional_llm_explanation
from .tools import EvidenceTools, fetch_all

_VALID_ID = re.compile(r"^[A-Za-z0-9_-]{3,40}$")


def investigate(
    student_id: str,
    section_id: str,
    admin: str = "demo-north",
    question: str = "",
    *,
    tools: EvidenceTools | None = None,
    use_llm: bool = False,
) -> dict:
    student_id, section_id = student_id.strip(), section_id.strip()
    if not _VALID_ID.fullmatch(student_id) or not _VALID_ID.fullmatch(section_id):
        raise ValueError("Student ID and section ID must be 3–40 letters, numbers, '-' or '_'.")
    if len(question) > 600:
        raise ValueError("Issue description is limited to 600 characters.")

    owned = tools is None
    tools = tools or EvidenceTools(os.getenv("LMS_API_URL", "http://127.0.0.1:8001"))
    try:
        observations = fetch_all(tools, student_id, section_id, admin)
    finally:
        if owned:
            tools.close()

    analysis = diagnose(observations)
    return {
        "student_id": student_id,
        "section_id": section_id,
        "admin": admin,
        "question": question,
        "analysis": analysis,
        "report_markdown": format_report(student_id, section_id, analysis, question),
        "ai_explanation": optional_llm_explanation(student_id, section_id, analysis) if use_llm else "LLM synthesis not requested; the report is rule-based.",
        "observations": observations,
        "tool_trace": [
            {"source": key, "method": x["method"], "endpoint": x["endpoint"], "http_status": x["status_code"], "result": "ok" if x["ok"] else (x["error"] or "error")}
            for key, x in observations.items()
        ],
    }
