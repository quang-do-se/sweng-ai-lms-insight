"""Transparent, deterministic correlation; hypotheses are never verified causes."""

from __future__ import annotations

from datetime import datetime


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _item(label: str, support: str, verify: str, confidence: str = "low") -> dict:
    return {"hypothesis": label, "support": support, "verify": verify, "confidence": confidence}


def diagnose(observations: dict[str, dict]) -> dict:
    result = {
        "classification": "Incomplete — evidence unavailable",
        "facts": [],
        "hypotheses": [],
        "missing_evidence": [],
        "next_steps": [],
        "caveats": [
            "Canvas created_at is enrollment-record creation; updated_at is last modification, not proof of an enroll action or its actor.",
            "An AT log outcome is what the AT application recorded; it does not independently prove the Canvas state changed.",
            "Synthetic fixture timestamps are UTC. This demo does not infer a root cause or perform administrative actions.",
        ],
        "timeline": [],
    }

    forbidden = [x for x in observations.values() if x["status_code"] in (401, 403)]
    if forbidden:
        result["classification"] = "Access denied"
        result["facts"].append("The mock API rejected the supplied demo identity or section scope.")
        result["next_steps"].append("Select a demo identity authorized for this section. In production, use authenticated SSO claims.")
        return result

    canvas_obs = observations.get("canvas")
    logs_obs = observations.get("at_logs")
    odin_obs = observations.get("odin")
    incomplete = [key for key in ("canvas", "at_logs", "odin") if not observations.get(key, {}).get("ok")]
    for key in incomplete:
        error = observations.get(key, {}).get("error") or "No response"
        result["missing_evidence"].append(f"{key}: {error}")

    canvas_data = (canvas_obs or {}).get("data") or {}
    logs_data = (logs_obs or {}).get("data") or {}
    odin_data = (odin_obs or {}).get("data") or {}
    canvas = canvas_data.get("enrollment") if canvas_data.get("found") else None
    logs = logs_data.get("events", [])
    odin = odin_data.get("record") if odin_data.get("found") else None

    if canvas_obs and canvas_obs["ok"]:
        if canvas:
            result["facts"].append(
                f"Canvas: {canvas['enrollment_state']} StudentEnrollment; created_at {canvas['created_at']}; last updated_at {canvas['updated_at']}."
            )
            result["timeline"].extend([
                {"timestamp": canvas["created_at"], "system": "Canvas", "event": "Enrollment record created (created_at)", "reference": str(canvas["id"])},
                {"timestamp": canvas["updated_at"], "system": "Canvas", "event": "Enrollment record last modified (updated_at)", "reference": str(canvas["id"])},
            ])
        else:
            result["facts"].append("Canvas: no enrollment record returned for this student and section.")

    if logs_obs and logs_obs["ok"]:
        if logs:
            last = max(logs, key=lambda x: parse_time(x["occurred_at"]))
            result["facts"].append(
                f"AT lms_enrollment_logs: {len(logs)} event(s); last recorded {last['action']} / {last['outcome']} "
                f"by {last['process']} at {last['occurred_at']} (event {last['event_id']})."
            )
            for event in logs:
                result["timeline"].append({
                    "timestamp": event["occurred_at"],
                    "system": "AT logs",
                    "event": f"{event['action']} / {event['outcome']} via {event['process']}",
                    "reference": f"{event['event_id']} · {event['correlation_id']}",
                })
        else:
            result["facts"].append("AT lms_enrollment_logs: no matching events returned (not proof no action occurred).")
            result["missing_evidence"].append("No AT events found; check log coverage, retention, and alternative writers.")

    if odin_obs and odin_obs["ok"]:
        if odin:
            result["facts"].append(
                f"ODIN: authoritative status {odin['status']} effective {odin['status_effective_at']} "
                f"(record {odin['source_record_version']})."
            )
            result["timeline"].append({
                "timestamp": odin["status_effective_at"],
                "system": "ODIN",
                "event": f"Source-of-truth status effective: {odin['status']}",
                "reference": odin["source_record_version"],
            })
        else:
            result["facts"].append("ODIN: no source-of-truth record returned for this student and section.")
            result["missing_evidence"].append("ODIN record missing; confirm identifiers and cross-system section mapping.")

    result["timeline"].sort(key=lambda x: parse_time(x["timestamp"]))

    if incomplete or (odin_obs and odin_obs["ok"] and odin is None):
        result["classification"] = "Incomplete — cannot reliably determine expected state"
        result["next_steps"].extend([
            "Restore or verify the missing source and retry the read-only investigation.",
            "Do not change Canvas enrollment based on partial evidence; escalate if the student is blocked or access is urgent.",
        ])
        return result

    canvas_active = bool(canvas and canvas["enrollment_state"] == "active")
    expected_active = odin["status"] == "enrolled"

    if canvas_active and not expected_active:
        result["classification"] = "Mismatch — active Canvas enrollment conflicts with ODIN"
        result["missing_evidence"].append(
            "Canvas audit/Live Events or request data is needed to attribute the latest Canvas modification to an actor or job."
        )
        latest = max(logs, key=lambda x: parse_time(x["occurred_at"])) if logs else None
        if (latest and latest["action"] == "enroll" and latest["outcome"] == "succeeded"
                and parse_time(latest["occurred_at"]) >= parse_time(odin["status_effective_at"])):
            result["hypotheses"].append(_item(
                f"{latest['process']} may have re-enrolled the student after the ODIN drop",
                f"Recorded enroll at {latest['occurred_at']} is after the ODIN status effective time. Canvas is currently active.",
                f"Inspect event {latest['event_id']} / correlation {latest['correlation_id']}, its ODIN snapshot, reconciliation rules, and associated Canvas API response.",
                "medium",
            ))
        elif latest and latest["action"] == "drop":
            result["hypotheses"].append(_item(
                "The recorded AT drop may not have produced the expected Canvas state",
                f"Last AT event is a drop ({latest['outcome']}) at {latest['occurred_at']}, but Canvas is still active.",
                f"Inspect event {latest['event_id']} / correlation {latest['correlation_id']} and the Canvas request/response; also check for later updates outside AT logs.",
                "medium",
            ))
        else:
            result["hypotheses"].append(_item(
                "Sync/reconciliation delay or an enrollment writer outside visible AT logs",
                "ODIN says not enrolled while Canvas still shows active; AT logs do not identify a conclusive change.",
                "Check queue states, retry history, and Canvas event/request audit.",
            ))
        result["next_steps"].extend([
            "Verify the ODIN effective status, section mapping, and whether an exception/override legitimately applies.",
            "Inspect the relevant AT job and Canvas audit/request evidence; escalate with event IDs and UTC timeline if unresolved.",
        ])
    elif not canvas_active and expected_active:
        result["classification"] = "Mismatch — expected ODIN enrollment is not active in Canvas"
        queued = [event for event in logs if event["action"] == "enroll" and event["outcome"] == "queued"]
        if queued:
            event = max(queued, key=lambda x: parse_time(x["occurred_at"]))
            result["hypotheses"].append(_item(
                "The enrollment may still be awaiting processing",
                f"AT event {event['event_id']} records an enroll in queued state at {event['occurred_at']}.",
                f"Check queue message / correlation {event['correlation_id']}, retries, and consumer health.",
                "medium",
            ))
        else:
            result["hypotheses"].append(_item(
                "Enrollment creation or activation may be delayed or unsuccessful",
                "ODIN expects enrollment; Canvas is not active.",
                "Check AT pipeline and Canvas errors, including inactive enrollment records if present.",
            ))
        result["next_steps"].extend([
            "Inspect the relevant consumer/queue and ensure mapping and term eligibility are correct.",
            "Recheck Canvas after the expected sync window; escalate if the processing SLA is exceeded.",
        ])
    else:
        result["classification"] = (
            "Consistent — Canvas active and ODIN enrolled" if expected_active
            else "Consistent at active/inactive level — neither source expects active access"
        )
        result["next_steps"].append(
            "No state mismatch detected; investigate timing, role, overrides, or the user-reported symptom if it persists."
        )
        if canvas and canvas["enrollment_state"] == "inactive":
            result["caveats"].append("Canvas inactive is not equivalent to a deleted enrollment; verify exact desired state.")
    return result


def format_report(student_id: str, section_id: str, analysis: dict, question: str = "") -> str:
    parts = [
        f"## {analysis['classification']}",
        f"**Student:** `{student_id}` · **Section:** `{section_id}`",
    ]
    if question:
        parts.append(f"**Reported issue:** {question[:350].replace(chr(10), ' ')}")
    parts.append("### Observed facts")
    parts.extend(f"- {fact}" for fact in analysis["facts"])
    if analysis["hypotheses"]:
        parts.append("### Possible explanations — hypotheses, not confirmed causes")
        for h in analysis["hypotheses"]:
            parts.append(f"- **{h['hypothesis']}** (*{h['confidence']} evidence strength*). {h['support']} **Verify:** {h['verify']}")
    if analysis["missing_evidence"]:
        parts.append("### Missing or unavailable evidence")
        parts.extend(f"- {item}" for item in analysis["missing_evidence"])
    parts.append("### Recommended read-only next steps")
    parts.extend(f"- {step}" for step in analysis["next_steps"])
    parts.append("### Interpretation limits")
    parts.extend(f"- {item}" for item in analysis["caveats"])
    return "\n\n".join(parts[:3]) + "\n\n" + "\n".join(parts[3:])
