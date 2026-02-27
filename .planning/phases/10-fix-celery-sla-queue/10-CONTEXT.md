# Phase 10: Fix Celery SLA Queue - Context

**Gathered:** 2026-02-27
**Status:** Ready for planning

<domain>
## Phase Boundary

Add `pipe_sla` to Celery worker queue configuration so the existing `sla_check_task` runs automatically. This closes the last 4 unsatisfied requirements (SLA-03, SLA-04, AUTO-03, AUTO-04). All application code already exists — this is an infrastructure/config fix only.

</domain>

<decisions>
## Implementation Decisions

### Claude's Discretion
- Worker topology: whether `pipe_sla` joins the default worker or gets a dedicated worker (recommend default worker for simplicity)
- Sweep frequency: currently 5 minutes via celery beat — keep as-is unless testing reveals issues
- Testing approach: verify the queue is consumed and the sweep executes end-to-end
- Error handling: existing code has time limits and singleton locks — no changes needed

</decisions>

<specifics>
## Specific Ideas

No specific requirements — this is a straightforward infrastructure fix. The entrypoint script (`docker-entrypoint.sh`) needs `pipe_sla` added to the `-Q` argument for the Celery worker.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 10-fix-celery-sla-queue*
*Context gathered: 2026-02-27*
