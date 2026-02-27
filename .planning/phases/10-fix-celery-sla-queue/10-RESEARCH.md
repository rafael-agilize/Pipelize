# Phase 10: Fix Celery SLA Queue - Research

**Researched:** 2026-02-27
**Domain:** Celery worker queue configuration, Docker entrypoint shell scripting
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- None locked — this is a pure infrastructure/config fix

### Claude's Discretion
- Worker topology: whether `pipe_sla` joins the default worker or gets a dedicated worker (recommend default worker for simplicity)
- Sweep frequency: currently 5 minutes via celery beat — keep as-is unless testing reveals issues
- Testing approach: verify the queue is consumed and the sweep executes end-to-end
- Error handling: existing code has time limits and singleton locks — no changes needed

### Deferred Ideas (OUT OF SCOPE)
- None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| SLA-03 | System marks cards as "late" when phase lead time is exceeded | `sla_check_task` already implements this via `SLAHandler.run_sla_sweep()` — blocked only by `pipe_sla` queue not being consumed |
| SLA-04 | System marks cards as "expired" when pipe-level time limit is exceeded | Same as SLA-03 — sweep handles both statuses in one pass |
| AUTO-03 | New trigger: "Card late" fires when a card's phase SLA is breached | `dispatch_pipe_sla_automations()` in `automation/tasks.py` already fires `sla_card_late` service type — blocked only by sweep not running |
| AUTO-04 | New trigger: "Card expired" fires when a card's pipe SLA is breached | Same as AUTO-03 — fires `sla_card_expired` service type via same dispatch path |
</phase_requirements>

## Summary

All application code for SLA enforcement and SLA automation triggers is already implemented and tested. The gap is purely operational: the `pipe_sla` Celery queue is declared in task routing (`CELERY_TASK_ROUTES`) and assigned to `sla_check_task`, but no worker is configured to consume it. As a result, the beat scheduler enqueues the task every 5 minutes, but it sits in Redis forever — nothing picks it up.

The fix is a single-line change to `backend/docker/docker-entrypoint.sh`: add `pipe_sla` to the `-Q` argument of the `celery-worker` command. The task, its Singleton lock, time limits, and sweep logic are all correct and already unit-tested in `test_sla_check_task.py`.

The CONTEXT.md confirms: recommend joining the default worker (simpler, no new container) rather than spinning up a dedicated worker.

**Primary recommendation:** Add `pipe_sla` to the `celery-worker` `-Q` list in `docker-entrypoint.sh`, then restart the celery container and verify the task executes via logs and Celery Flower.

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Celery | Project-installed | Distributed task queue | Baserow's task infrastructure |
| celery-singleton | Project-installed | Prevent duplicate task execution | Already used by `sla_check_task` |
| RedBeat | Project-installed | Redis-backed periodic task scheduler | Already used by `celery-beat-worker` |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Docker Compose | v2 | Container orchestration | Worker restart after config change |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Default worker (`-Q celery,automation_workflow,pipe_sla`) | Dedicated `pipe_sla` worker | Dedicated worker adds memory overhead and a new container — only worthwhile if SLA sweep is heavy enough to starve other tasks, which it won't be at this scale |

## Architecture Patterns

### Existing Queue Architecture

```
docker-entrypoint.sh celery-worker:
  default-worker:  -Q celery,automation_workflow          ← pipe_sla MISSING here
  combined-worker: -Q celery,export,automation_workflow   ← also missing pipe_sla

docker-entrypoint.sh celery-exportworker:
  export-worker:   -Q export

CELERY_TASK_ROUTES (base.py):
  sla_check_task → queue: "pipe_sla"                     ← routed but unconsumed

celery-beat-worker: enqueues sla_check_task every 5 min  ← enqueues into dead queue
```

The entire chain is wired except the last link: no worker listens on `pipe_sla`.

### Pattern: Adding a Queue to an Existing Worker

**What:** Append the new queue name to the comma-separated `-Q` list in the `start_celery_worker` call.

**When to use:** When the new task has similar resource profile to tasks already on that worker.

**Example (current vs. fixed):**
```bash
# Current (broken — pipe_sla tasks queue up forever in Redis):
start_celery_worker -Q celery,automation_workflow -n default-worker@%h "${@:2}"

# Fixed (pipe_sla tasks now consumed by the default worker):
start_celery_worker -Q celery,automation_workflow,pipe_sla -n default-worker@%h "${@:2}"
```

The combined (minimal) path also needs the same addition:
```bash
# Current:
start_celery_worker -Q celery,export,automation_workflow -n default-worker@%h "${@:2}"

# Fixed:
start_celery_worker -Q celery,export,automation_workflow,pipe_sla -n default-worker@%h "${@:2}"
```

### Anti-Patterns to Avoid

- **Adding pipe_sla to the export worker:** The export worker is intentionally separate for slow/large jobs. SLA sweep is a fast periodic task — it belongs on the default worker.
- **Creating a third worker container for pipe_sla:** Adds memory overhead (~200MB) for one tiny task. Not justified.
- **Removing `queue="pipe_sla"` from the task and using `celery` queue:** Loses the ability to scale SLA processing independently in the future. Keep the named queue, just make it consumed.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Duplicate-run prevention | Custom locking code | `celery-singleton` (already used) | Already handles distributed locks via Redis |
| Periodic scheduling | Custom cron | RedBeat + `setup_periodic_tasks` (already used) | Already wired in `tasks.py` |

**Key insight:** Zero new code is needed for the sweep logic, locking, or scheduling. This is a one-word config fix.

## Common Pitfalls

### Pitfall 1: Forgetting the BASEROW_RUN_MINIMAL Combined Path

**What goes wrong:** The standard path (`celery-worker` without `BASEROW_RUN_MINIMAL`) is fixed but the combined path (when `BASEROW_RUN_MINIMAL=1` and `BASEROW_AMOUNT_OF_WORKERS=1`) is missed.

**Why it happens:** Two branches in `docker-entrypoint.sh` — one for standard, one for minimal mode — both need `pipe_sla`.

**How to avoid:** Update both branches in the `celery-worker` case block:
```bash
# Branch 1: minimal combined worker
start_celery_worker -Q celery,export,automation_workflow,pipe_sla ...

# Branch 2: standard worker
start_celery_worker -Q celery,automation_workflow,pipe_sla ...
```

**Warning signs:** Tasks route correctly in standard dev but fail in minimal/single-worker deployments.

### Pitfall 2: Beat Not Re-Registering the Task After Worker Restart

**What goes wrong:** Developer restarts only the celery container but not the beat container. Beat continues using the cached schedule.

**Why it happens:** RedBeat stores the schedule in Redis. The schedule entry for `sla_check_task` is already there from Phase 8. Only the worker needs restart.

**How to avoid:** Restart only the `celery` (worker) container. Beat and the schedule are fine.

**Warning signs:** Queue is consumed but task never executes — beat container is the problem if this happens.

### Pitfall 3: Singleton Lock Stuck in Redis After Worker Kill

**What goes wrong:** If the celery container is killed mid-task (e.g., during a force-restart), the Singleton lock may remain in Redis, preventing the next invocation for up to 5 minutes (`lock_expiry=300`).

**Why it happens:** `celery_singleton` sets a Redis key as the lock. If the task process dies without cleanup, the key stays until expiry.

**How to avoid:** This is expected behavior and acceptable. The `lock_expiry=SLA_CHECK_TIME_LIMIT` (300s) means the lock auto-expires. No workaround needed for dev.

**Warning signs:** Task doesn't run for the first interval after a forced worker restart — this is normal.

### Pitfall 4: Verifying Execution in Dev Without Flower

**What goes wrong:** Developer checks the queue is configured but doesn't verify the task actually executed.

**Why it happens:** The task runs silently; no visible side effect unless cards have SLA deadlines in the past.

**How to avoid:** Use Docker logs to confirm execution:
```bash
docker logs baserow-celery-1 --tail 50 | grep sla_check_task
```
Or inspect via Celery Flower (http://localhost:5555) — task should appear in the task history.

For end-to-end verification, set an SLA deadline in the past via Django shell and confirm status changes.

## Code Examples

### The Exact Change in docker-entrypoint.sh

```bash
# File: backend/docker/docker-entrypoint.sh
# Lines 373-380 (celery-worker case block)

    celery-worker)
      if [[ -n "${BASEROW_RUN_MINIMAL}" && $BASEROW_AMOUNT_OF_WORKERS == "1" ]]; then
        export OTEL_SERVICE_NAME="celery-worker-combined"
        echo "Starting combined celery and export worker..."
        start_celery_worker -Q celery,export,automation_workflow,pipe_sla -n default-worker@%h "${@:2}"
      else
        export OTEL_SERVICE_NAME="celery-worker"
        start_celery_worker -Q celery,automation_workflow,pipe_sla -n default-worker@%h "${@:2}"
      fi
    ;;
```

### Existing Task Definition (no changes needed)

```python
# File: backend/src/baserow/contrib/pipe/tasks.py — already correct
@app.task(
    base=Singleton,
    queue="pipe_sla",           # ← Queue name set correctly
    raise_on_duplicate=False,
    soft_time_limit=SLA_CHECK_TIME_LIMIT,
    time_limit=SLA_CHECK_TIME_LIMIT,
    lock_expiry=SLA_CHECK_TIME_LIMIT,
)
def sla_check_task():
    from baserow.contrib.pipe.services.sla import SLAHandler
    SLAHandler.run_sla_sweep()
```

### Existing Task Route (no changes needed)

```python
# File: backend/src/baserow/config/settings/base.py — already correct
CELERY_TASK_ROUTES = {
    ...
    "baserow.contrib.pipe.tasks.sla_check_task": {"queue": "pipe_sla"},
}
```

### Verification Commands

```bash
# 1. Restart only the celery worker container
docker compose -f docker-compose.yml -f docker-compose.dev.yml restart celery

# 2. Check the worker is now consuming pipe_sla queue
docker logs baserow-celery-1 --tail 20

# Expected log output (worker announces queues on startup):
# [config]
# .> app:         baserow:...
# .> transport:   redis://redis:6379/0
# .> results:     disabled://
# .> concurrency: 1 (prefork)
# .> task events: OFF (enable -E to monitor tasks in this worker)
# [queues]
# .> celery           exchange=celery(direct) key=celery
# .> automation_workflow  exchange=...
# .> pipe_sla         exchange=pipe_sla(direct) key=pipe_sla  ← must appear

# 3. Force trigger the task immediately (from Django shell)
docker exec -it baserow-celery-1 celery -A baserow call baserow.contrib.pipe.tasks.sla_check_task

# 4. Create an overdue card scenario and verify status changes
docker exec baserow-backend-1 python -c "
import django; django.setup()
from baserow.contrib.pipe.tasks import sla_check_task
sla_check_task.run()  # Bypass Celery, run directly
print('Sweep complete')
"
```

### End-to-End Test Pattern

```python
# Minimal end-to-end test (existing test file already has this):
# backend/tests/baserow/contrib/pipe/test_sla_check_task.py

def test_sweep_marks_card_late(self, data_fixture):
    """Card with expired phase deadline and on_time status becomes late."""
    from baserow.contrib.pipe.tasks import sla_check_task

    # ... create pipe, phase, card with past deadline ...
    card = self._create_card(pipe, phase, user, sla_status="on_time", phase_deadline=past)

    sla_check_task.run()

    card.refresh_from_db()
    assert card.sla_status == "late"
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| All tasks on `celery` queue | Named queues per domain | Baserow baseline | Allows worker isolation and scaling per queue type |
| Celery beat with file-based schedule | RedBeat (Redis-backed schedule) | Baserow baseline | Distributed-safe, no file lock contention |

**Deprecated/outdated:**
- N/A — this phase uses only existing, stable patterns.

## Open Questions

1. **Does the dev docker-compose.dev.yml celery service use `watch-py celery-worker`?**
   - What we know: Yes — line 123 in `docker-compose.dev.yml`: `command: "watch-py celery-worker"`. This means code changes auto-reload the worker in dev.
   - What's unclear: Nothing — the reload mechanism works for entrypoint changes too after a `docker compose restart celery`.
   - Recommendation: After editing `docker-entrypoint.sh`, restart the container; no rebuild needed.

2. **Will adding `pipe_sla` to the worker queue cause task competition with existing tasks?**
   - What we know: `sla_check_task` is a Singleton with `raise_on_duplicate=False` — duplicate invocations are silently dropped. The task runs once per 5 minutes for ~1-2 seconds. No meaningful contention.
   - What's unclear: Nothing — contention is not a concern.
   - Recommendation: No action needed.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest + pytest-django |
| Config file | `backend/pytest.ini` |
| Quick run command | `docker exec baserow-backend-1 python -m pytest tests/baserow/contrib/pipe/test_sla_check_task.py -x -q` |
| Full suite command | `docker exec baserow-backend-1 python -m pytest tests/baserow/contrib/pipe/ -x -q` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SLA-03 | Sweep marks overdue cards as "late" | integration | `pytest tests/baserow/contrib/pipe/test_sla_check_task.py::TestSlaCheckTaskIntegration::test_sweep_marks_card_late -x` | ✅ Already exists |
| SLA-04 | Sweep marks overdue cards as "expired" | integration | `pytest tests/baserow/contrib/pipe/test_sla_check_task.py::TestSlaCheckTaskIntegration::test_sweep_marks_card_expired -x` | ✅ Already exists |
| AUTO-03 | Late automation fires when sweep detects breach | integration | `pytest tests/baserow/contrib/pipe/test_sla_check_task.py -x -k late` | ✅ Covered by existing sweep test (dispatch is exercised) |
| AUTO-04 | Expired automation fires when sweep detects breach | integration | `pytest tests/baserow/contrib/pipe/test_sla_check_task.py -x -k expired` | ✅ Covered by existing sweep test |

### Sampling Rate

- **Per task commit:** `pytest tests/baserow/contrib/pipe/test_sla_check_task.py -x -q`
- **Per wave merge:** Same (only one plan in this phase)
- **Phase gate:** Above suite green + manual docker log verification

### Wave 0 Gaps

None — existing test infrastructure covers all phase requirements. All tests in `test_sla_check_task.py` already pass against the existing sweep logic. No new test files needed.

## Sources

### Primary (HIGH confidence)

- Direct file inspection: `backend/docker/docker-entrypoint.sh` lines 372-395 — confirmed current `-Q` arguments missing `pipe_sla`
- Direct file inspection: `backend/src/baserow/config/settings/base.py` line 183 — confirmed `CELERY_TASK_ROUTES` routes `sla_check_task` to `pipe_sla`
- Direct file inspection: `backend/src/baserow/contrib/pipe/tasks.py` — confirmed task is `queue="pipe_sla"`, Singleton, 5-min interval
- Direct file inspection: `backend/tests/baserow/contrib/pipe/test_sla_check_task.py` — confirmed all integration tests exist

### Secondary (MEDIUM confidence)

- Celery documentation (standard knowledge): `-Q` flag accepts comma-separated queue names; adding a queue to an existing worker requires only a restart, not a rebuild

### Tertiary (LOW confidence)

- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — directly inspected all relevant files; no external library uncertainty
- Architecture: HIGH — the gap is unambiguous (queue routed but not consumed)
- Pitfalls: HIGH — all pitfalls derived from direct code reading, not speculation

**Research date:** 2026-02-27
**Valid until:** 2026-04-01 (stable — config files don't change often)
