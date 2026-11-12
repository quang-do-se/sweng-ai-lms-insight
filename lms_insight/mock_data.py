"""Entirely synthetic examples. Never replace these fixtures with student PII."""

from __future__ import annotations

# These are labels for processes that might appear in an AT enrollment log.
KNOWN_PROCESSES = [
    "rte-queue",
    "async-processor",
    "acc-faculty-enrollment-consumer",
    "canvas-enrollment-limits",
    "lms-manager",
    "pending-enrollments-consumer",
    "batch-reconciliation",
    "manual-reconciliation",
]

# Demo only: the X-Demo-Admin header is user-controlled and is NOT authentication.
DEMO_SCOPES = {
    "demo-north": {"sec-101", "sec-102"},
    "demo-south": {"sec-103"},
    "demo-all": {"sec-101", "sec-102", "sec-103"},
}

SCENARIOS = {
    "unexpected_reenrollment": {
        "label": "Unexpected re-enrollment after ODIN drop",
        "student_id": "stu-1001",
        "section_id": "sec-101",
        "question": "Why is this student active in Canvas after being dropped in ODIN?",
    },
    "correct_enrollment": {
        "label": "Consistent enrollment — no mismatch",
        "student_id": "stu-1002",
        "section_id": "sec-101",
        "question": "Is this Canvas enrollment expected?",
    },
    "drop_not_reflected": {
        "label": "AT drop logged, but Canvas still active",
        "student_id": "stu-1003",
        "section_id": "sec-102",
        "question": "Why is Canvas still active after an AT drop action?",
    },
    "pending_enrollment": {
        "label": "ODIN enrolled, Canvas record not found",
        "student_id": "stu-1004",
        "section_id": "sec-102",
        "question": "Where is this student's Canvas enrollment?",
    },
    "odin_outage": {
        "label": "ODIN service unavailable — incomplete evidence",
        "student_id": "stu-1005",
        "section_id": "sec-103",
        "question": "Can you confirm whether this enrollment should exist?",
    },
    "south_healthy": {
        "label": "South section — demonstrates scoped access",
        "student_id": "stu-1006",
        "section_id": "sec-103",
        "question": "Validate this section enrollment.",
    },
}

# Canvas records are modeled on the Enrollment API shape; updated_at is last
# modified, NOT necessarily the timestamp when a student was enrolled.
CANVAS = {
    ("stu-1001", "sec-101"): {"id": 9001, "user_id": "stu-1001", "course_section_id": "sec-101", "type": "StudentEnrollment", "enrollment_state": "active", "created_at": "2026-08-20T12:00:00Z", "updated_at": "2026-11-09T08:12:00Z"},
    ("stu-1002", "sec-101"): {"id": 9002, "user_id": "stu-1002", "course_section_id": "sec-101", "type": "StudentEnrollment", "enrollment_state": "active", "created_at": "2026-09-02T15:00:00Z", "updated_at": "2026-09-02T15:00:00Z"},
    ("stu-1003", "sec-102"): {"id": 9003, "user_id": "stu-1003", "course_section_id": "sec-102", "type": "StudentEnrollment", "enrollment_state": "active", "created_at": "2026-08-15T10:00:00Z", "updated_at": "2026-11-10T08:00:00Z"},
    ("stu-1005", "sec-103"): {"id": 9005, "user_id": "stu-1005", "course_section_id": "sec-103", "type": "StudentEnrollment", "enrollment_state": "active", "created_at": "2026-10-01T13:00:00Z", "updated_at": "2026-11-10T18:00:00Z"},
    ("stu-1006", "sec-103"): {"id": 9006, "user_id": "stu-1006", "course_section_id": "sec-103", "type": "StudentEnrollment", "enrollment_state": "inactive", "created_at": "2026-08-15T10:00:00Z", "updated_at": "2026-11-09T11:00:00Z"},
}

# AT log outcome means what an AT process *recorded*, not independently
# confirmed completion in Canvas. Correlation IDs are fictional.
AT_LOGS = [
    {"event_id": "evt-101", "student_id": "stu-1001", "section_id": "sec-101", "process": "rte-queue", "action": "enroll", "outcome": "succeeded", "occurred_at": "2026-08-20T12:01:00Z", "correlation_id": "corr-101"},
    {"event_id": "evt-102", "student_id": "stu-1001", "section_id": "sec-101", "process": "async-processor", "action": "drop", "outcome": "succeeded", "occurred_at": "2026-11-09T08:05:00Z", "correlation_id": "corr-102"},
    {"event_id": "evt-103", "student_id": "stu-1001", "section_id": "sec-101", "process": "batch-reconciliation", "action": "enroll", "outcome": "succeeded", "occurred_at": "2026-11-09T08:10:00Z", "correlation_id": "corr-103"},
    {"event_id": "evt-201", "student_id": "stu-1002", "section_id": "sec-101", "process": "lms-manager", "action": "enroll", "outcome": "succeeded", "occurred_at": "2026-09-02T14:59:00Z", "correlation_id": "corr-201"},
    {"event_id": "evt-301", "student_id": "stu-1003", "section_id": "sec-102", "process": "acc-faculty-enrollment-consumer", "action": "enroll", "outcome": "succeeded", "occurred_at": "2026-08-15T10:00:00Z", "correlation_id": "corr-301"},
    {"event_id": "evt-302", "student_id": "stu-1003", "section_id": "sec-102", "process": "manual-reconciliation", "action": "drop", "outcome": "succeeded", "occurred_at": "2026-11-10T09:00:00Z", "correlation_id": "corr-302"},
    {"event_id": "evt-401", "student_id": "stu-1004", "section_id": "sec-102", "process": "pending-enrollments-consumer", "action": "enroll", "outcome": "queued", "occurred_at": "2026-11-11T08:25:00Z", "correlation_id": "corr-401"},
    {"event_id": "evt-501", "student_id": "stu-1005", "section_id": "sec-103", "process": "canvas-enrollment-limits", "action": "enroll", "outcome": "succeeded", "occurred_at": "2026-11-10T17:59:00Z", "correlation_id": "corr-501"},
    {"event_id": "evt-601", "student_id": "stu-1006", "section_id": "sec-103", "process": "batch-reconciliation", "action": "drop", "outcome": "succeeded", "occurred_at": "2026-11-09T10:59:00Z", "correlation_id": "corr-601"},
]

ODIN = {
    ("stu-1001", "sec-101"): {"status": "dropped", "status_effective_at": "2026-11-09T08:00:00Z", "source_record_version": "odin-v120"},
    ("stu-1002", "sec-101"): {"status": "enrolled", "status_effective_at": "2026-08-30T12:00:00Z", "source_record_version": "odin-v201"},
    ("stu-1003", "sec-102"): {"status": "dropped", "status_effective_at": "2026-11-10T08:15:00Z", "source_record_version": "odin-v302"},
    ("stu-1004", "sec-102"): {"status": "enrolled", "status_effective_at": "2026-11-11T08:00:00Z", "source_record_version": "odin-v403"},
    ("stu-1005", "sec-103"): {"status": "dropped", "status_effective_at": "2026-11-10T16:00:00Z", "source_record_version": "odin-v502"},
    ("stu-1006", "sec-103"): {"status": "dropped", "status_effective_at": "2026-11-09T10:30:00Z", "source_record_version": "odin-v602"},
}
