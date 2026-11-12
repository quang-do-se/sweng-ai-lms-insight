# LMS Insight — Implementation-ready MVP instruction

## 1. Purpose
Build **LMS Insight**, a read-only, evidence-driven AI-assisted diagnostic agent for Academic Technology (AT) administrators. It should accelerate investigation of Canvas LMS enrollment discrepancies by fetching and correlating observations across (1) Canvas LMS, (2) AT application enrollment logs, and (3) ODIN, the designated source of truth for enrollment state. It must distinguish observed facts from hypotheses and propose safe verification/escalation steps, rather than modifying enrollments.

## 2. First supported diagnostic
**Question:** "A student is enrolled in a Canvas section but should not be. Why might this have happened?"

The operating data flow is `ODIN -> AT applications -> Canvas`. The agent must accept `student_id`, `section_id`, and the authenticated AT admin identity (plus optional problem context). The agent should:

1. Validate inputs and confirm the user is authorized to inspect the section **within each server-side tool/API**.
2. Read the matching Canvas student enrollment(s), including state, Canvas enrollment ID, `created_at`, and `updated_at`. Treat `updated_at` as the **last record modification**, not the time or actor of an enroll action. Detect zero, one, or multiple records; a production adapter must account for all relevant Canvas roles/states and pagination.
3. Read AT's `lms_enrollment_logs` history for the specific student/section, including process name, action (`enroll`/`drop`), time, recorded outcome, and event/correlation ID. Potential writers include `rte-queue`, `async-processor`, `acc-faculty-enrollment-consumer`, `canvas-enrollment-limits`, `lms-manager`, `pending-enrollments-consumer`, `batch-reconciliation`, and `manual-reconciliation`.
4. Read ODIN's authoritative effective enrollment status and effective timestamp, using the agreed cross-system identity and section mapping.
5. Normalize timestamps to UTC and build a chronological **evidence timeline** with each fact's system, original event type, timestamp, and source reference. Distinguish system event time from retrieval time and queued/logged action from confirmed Canvas state.
6. Compare expected ODIN state with observed Canvas state; label findings as `consistent`, `mismatch`, `incomplete`, or `access denied`.
7. Report evidence, possible causes **explicitly labeled hypotheses**, gaps/unknowns, and the next best read-only verification steps. Do not assert a root cause solely because a process's log time is near Canvas `updated_at`.
8. Provide event identifiers and a compact escalation summary if investigation still requires a developer.

## 3. MVP solution constraints

- Python implementation with a **Gradio** interface.
- A separate mock **HTTP API built with FastAPI** for Canvas, AT logs, and ODIN. The agent must make real HTTP calls to these mock endpoints; do not place fixture values directly in the diagnosis function.
- Entirely synthetic/anonymized fixture data, with multiple scenarios: accidental re-enrollment, correct enrollment, AT drop but Canvas still active, queued enrollment not yet visible in Canvas, ODIN failure, and permission denial.
- Tool-level, least-privilege **read authorization**. For this local demo a clearly labeled, insecure identity selector may simulate a scoped admin. Production implementation must replace this with server-validated SSO/OIDC identity and policies; never trust an identity header supplied by a browser.
- **No mutation tools** (no enrollment/drop/repair commands, no database writes, no process restarts).
- Safe degraded behavior: if any critical data source is unavailable, present partial observations and declare the conclusion incomplete. Never treat a failure, 403, or 404 as equivalent to a non-enrollment result.
- Auditable trace of each tool request, endpoint and HTTP status. Separate raw evidence and a timestamped timeline from the interpretation.
- Deterministic, testable correlation logic drives factual findings. An **LLM** can explain the retrieved evidence in plain language but may not override source data, authorization results, or tool outcomes; no API key should be required for baseline use.
- Provide a README, reproducible local launch command, unit/integration tests, and explicit limitations.

## 4. Output contract

Each investigation should show:

1. A summary classification, student and section IDs, and scoped identity.
2. Verified **Canvas** status and timestamps, **AT** history (process/action/outcome/correlation), and **ODIN** effective status.
3. Chronological event timeline with UTC timestamps and references.
4. Hypotheses with supporting and missing evidence, including ways to validate each hypothesis.
5. Concrete read-only next checks and an escalation trigger.
6. Source errors, permissions and freshness limitations; no invented records or unsupported root-cause claims.

## 5. Acceptance tests

- For the unexpected enrollment scenario, all three endpoints are called; the report flags a mismatch and notes that a particular reconciliation process **may have** re-enrolled the student after ODIN dropped them without claiming proof.
- For a healthy enrollment, no mismatch or speculative root cause is invented.
- For a logged drop that did not reflect in Canvas, the result explains that the AT log outcome does not establish a successful Canvas state change.
- For a queued enrollment, the UI states that the record is not yet active and points to the queue/correlation ID.
- For ODIN HTTP 503, the diagnosis remains explicitly `incomplete` and no remediation is triggered.
- For an out-of-scope admin, the mock API returns HTTP 403 **without disclosing student/section records**; the agent stops the investigation.
- No POST, PUT, PATCH, or DELETE endpoints or action tools are exposed for enrollment state.
- The demo works with no external services or LLM key, and the Gradio UI displays raw observations, timeline, log history, and the tool trace.

## 6. Later phases (outside the initial MVP)

After validating the single diagnostic, expand to production Canvas API adapters, ODIN and EDB read services, log-search/queue inspections, other LMS issues, and finally optional approved administrative actions with explicit human authorization and auditing. Introduce an MCP tool server if shared tool discovery/invocation across multiple agents is useful; **MCP is an integration choice, not a prerequisite for this first workflow**.
