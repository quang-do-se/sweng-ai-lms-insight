# Open decisions before moving beyond the mock MVP

## Must settle before connecting real systems

1. **Identity mapping**: Which IDs do admins enter (Canvas user ID, SIS user ID, ODIN person ID)? What are the authoritative course/section crosswalk keys, including cross-listed and merged sections?
2. **Status and timing policy**: Which ODIN statuses and effective dates mean that Canvas enrollment should be `active`, `inactive`, `completed`, or deleted? What lag is acceptable after a source-of-truth transition? How are overrides, faculty adds, exceptions, and future-dated enrollments handled?
3. **Meaning of `lms_enrollment_logs`**: Does `succeeded` mean queued, API accepted, Canvas response 2xx, or subsequently verified? Is the log complete across **all** eight writers? Are retries, failures, replays, reconciliation runs, manual interventions and correlation IDs recorded? What is the retention period?
4. **Canvas audit fidelity**: Is `GET /courses/:course_id/enrollments` (or another endpoint) accessible with the appropriate permissions, and are enrollment records filtered by student ID/section properly? What data/events can show who changed the enrollment, as opposed to just `updated_at`? Are SIS imports another writer?
5. **Authorization and privacy**: Which AT admin roles may see which sections/student data and event logs? What is the institutional policy for student PII, LLM provider transmission, retention, and audit? Where will secrets/tokens live?

## Agree before pilot evaluation

6. **Escalation boundary**: When is a discrepancy urgent? What evidence should be bundled for developers? Who approves any corrective action and what is the rollback process (later phase)?
7. **Success metrics**: Baseline and target for time-to-diagnosis, solved-without-developer percentage, false-positive rate, evidence accuracy, and permission violations. What are the initial 10–20 synthetic/sanitized test cases?
8. **Nonfunctional constraints**: Deployment environment, production topology, timeouts/retries, rate limiting, data freshness expectations, observability, and expected concurrent admins.
9. **Initial agent interface**: Should the first user experience be just a structured student/section form, or a natural-language chat? The demo chooses the structured route to avoid ambiguous identifiers.
10. **Expansion scope**: Which operational requests come next, which require write tools, and is MCP preferable to a REST API for your team's shared tooling?
