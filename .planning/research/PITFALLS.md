# Pitfalls Research

**Domain:** Workflow Engine Addition to Existing No-Code Platform (Baserow + Pipefy-style Pipe)
**Researched:** 2026-02-25
**Confidence:** HIGH (codebase inspection + verified sources)

---

## Critical Pitfalls

### Pitfall 1: SLA Business-Hours Calculation Silently Breaks at DST Transitions

**What goes wrong:**
SLA deadlines computed during Daylight Saving Time transitions produce incorrect elapsed-time results. A card entering a phase at 01:30 am on the ambiguous hour when clocks fall back gets an SLA deadline that is 1 hour too early or too late. Business-hours-aware calculations that use naive arithmetic (e.g., `timedelta` subtraction without timezone normalization) silently accumulate errors across DST boundaries. Celery beat tasks that re-evaluate SLA status on a fixed interval may fire at the wrong wall-clock time on the day clocks change.

**Why it happens:**
Baserow's `TIME_ZONE = "UTC"` with `USE_TZ = True` stores all datetimes in UTC. Developers compute business-hours by converting to a per-workspace local timezone using `pytz.localize()` or `ZoneInfo`, then subtract intervals. The pitfall is that `datetime + timedelta` in a DST-aware timezone must be followed by `normalize()` (pytz) or recalculated after each crossing. Without this, arithmetic on local time produces the wrong UTC anchor for the SLA deadline. For example, subtracting 1 minute from `2002-10-27 01:00 EST` returns `00:59 EST` instead of the correct `01:59 EDT`.

**How to avoid:**
- Always store SLA deadlines as UTC in the database. Never store them in local time.
- When computing elapsed business hours, convert both timestamps to UTC first, iterate over each calendar day in the range, apply the business-hours window in the workspace timezone using `ZoneInfo` (Python 3.9+), and sum only the UTC-based intervals that fall within business hours.
- Use `zoneinfo` (stdlib, Python 3.9+) rather than `pytz` for new code — it avoids the `normalize()` footgun. Baserow's `field_types.py` already imports `from zoneinfo import ZoneInfo` (line 24), so this is consistent with the existing codebase.
- Write dedicated unit tests that create a card 30 minutes before a DST spring-forward, one at the ambiguous fall-back hour, and one at midnight on a DST boundary. Assert that the computed deadline equals the expected UTC value.
- For the per-workspace holiday calendar, store holidays as date-only values in UTC (they are date-aware, not timezone-aware). When checking if a day is a holiday, convert the UTC datetime to workspace timezone, extract the date, then look up.

**Warning signs:**
- SLA expirations clustering 1 hour off on the day clocks change.
- Tests pass in UTC-only CI but reports from users in `America/Sao_Paulo` or `Europe/Lisbon` show wrong deadlines.
- Business-hours unit tests that only cover non-DST months.

**Phase to address:** Phase 3 — SLA Governance (first time SLA calculations are implemented). Write the business-hours library in isolation with a test suite covering all edge cases before wiring it into the Card model.

---

### Pitfall 2: Phase Transition Race Condition — Card Moved to Two Phases Simultaneously

**What goes wrong:**
Two concurrent requests (e.g., an automation trigger and a user drag-and-drop in the Kanban view) both read the card's `current_phase_id = Phase A`, validate the transition, and both write `current_phase_id = Phase B`. The second write succeeds without knowing the first already ran. Worse, if two different automations fire simultaneously and each targets a different destination phase, the card ends up in whichever phase was written last with no error raised. The SLA clock for Phase B is started twice; audit history records two entries for the same transition.

**Why it happens:**
Django ORM's `model.save()` performs an unconditional UPDATE. Without an optimistic lock or `SELECT FOR UPDATE`, the check-then-act pattern is not atomic. Baserow's automation system already uses `atomic_with_retry_on_deadlock()` (visible in `automation/workflows/tasks.py`), but this only covers deadlocks — it does not prevent two transactions from both reading the same stale `current_phase_id` before either writes.

**How to avoid:**
- Use `Card.objects.select_for_update().get(pk=card_id)` inside an atomic transaction for every phase transition. This acquires a row-level lock and forces the second request to wait until the first commits.
- After acquiring the lock, re-validate the transition is still legal (the card's phase may have changed while waiting for the lock). Raise a domain exception if not.
- For Celery-triggered transitions, wrap the task body in `select_for_update` the same way — Celery tasks run in separate worker processes and the DB lock is the only shared gate.
- Do NOT rely on Redis locks as the sole gate for state transitions: Redis TTL expiry can release a lock before the DB transaction commits in a slow worker.
- Model the card's state on a dedicated `current_phase` FK with a database-level constraint that validates legal transitions using a PostgreSQL check constraint or trigger if the set of valid source-destination pairs is small.

**Warning signs:**
- Duplicate audit-log entries for the same card + same phase + same timestamp within milliseconds.
- SLA `started_at` is null for a card that is clearly in a phase.
- Integration tests pass individually but fail under `pytest-xdist` with parallel execution.

**Phase to address:** Phase 2 — Pipe Core Models & Phase State Machine. Define the transition method on the `Card` model using `select_for_update` from the start. Never build the Kanban API endpoint without this guard in place.

---

### Pitfall 3: New Field Type Registration Breaks Existing Formula Engine and Export System

**What goes wrong:**
Registering a new `FieldType` (e.g., `CurrencyFieldType`) without implementing every required interface method causes cascading failures across Baserow's formula engine, export/import system, search indexing, and `ALTER TABLE` column migration paths. The errors are not caught at registration time — they surface only when the formula engine tries to call `get_search_expression()`, when an export job runs `get_export_value()`, or when a field type conversion is attempted via `get_alter_column_prepare_old_value()`. Because `field_types.py` is 7,505 lines (28 field types), it is easy to miss non-abstract methods that have silent default behaviors that are wrong for your new type.

**Why it happens:**
`FieldType` (in `registries.py`) uses a mix of abstract methods (true contracts enforced at runtime), non-abstract methods with sensible defaults (that may not suit the new type), and mixin classes (`CollationSortMixin`, `ReadOnlyFieldType`, `FormulaFieldType`, etc.) that activate additional required methods. Developers copy the simplest existing field type (e.g., `TextFieldType`) and miss that `CurrencyFieldType` needs custom `contains_query`, `get_export_value`, `force_same_type_alter_column`, and `get_alter_column_prepare_old_value` implementations. The formula engine calling `get_search_expression()` on a type that returns `None` does not raise immediately — it silently produces broken formula results.

**How to avoid:**
- Review the full `FieldType` interface (all ~80 methods in `registries.py`) before writing any field type. Create a checklist of which you override vs. inherit.
- Write a parametrized test for each new field type that runs the same suite used for existing types: `test_fieldtype_interface_completeness`. Baserow's test suite has tests like `test_*_field_type.py` — run those fixtures against your new types.
- Explicitly implement `get_search_expression`, `get_export_value`, `get_alter_column_prepare_old_value`, and `get_alter_column_prepare_new_value` — do not rely on defaults.
- Test field type conversion paths: create a `TextField`, convert it to `CurrencyField`, and back. The `get_alter_column_prepare_*` path exercises SQL generation that is only tested end-to-end.
- For `CPF/CNPJFieldType`, extend `CharFieldMatchingRegexFieldType` (line 372 of `field_types.py`) which already handles regex validation and search — do not build from `FieldType` from scratch.
- For `AssigneeSelectFieldType`, study `MultipleCollaboratorsFieldType` (line 6706) which handles the user FK pattern, lazy user resolution, and WebSocket broadcast format.

**Warning signs:**
- `NotImplementedError` in production from an export job or formula evaluation, not in development tests.
- Formula cells showing `#error` or empty when referencing the new field type.
- Field type conversion in the UI silently produces NULL values in the new column.

**Phase to address:** Phase 1 — New Field Types. Build field types in strict isolation before any Pipe feature depends on them. Run the full existing field type test suite against each new type before merging.

---

### Pitfall 4: Celery Beat SLA Deadline Poller Runs Duplicate or Missed Evaluations in Multi-Worker Deployments

**What goes wrong:**
The SLA deadline monitoring task (a periodic Celery beat task that flags cards as `late`, `overdue`, or `expired`) runs on multiple workers simultaneously when multiple `celery-beat` containers are deployed. Each worker independently queries for cards with `sla_deadline <= now()` and transitions them — creating duplicate audit entries, double-firing automation triggers, and double-sending alert notifications. Alternatively, a single beat instance with a coarse polling interval (e.g., every 5 minutes) misses the 1-minute window where a card crossed from `late` to `overdue`.

**Why it happens:**
Celery beat by design runs on a single scheduler, but production deployments often run beat in HA mode with multiple replicas for availability. Without a distributed lock or a `claimed_by` pattern, two schedulers fire the same task at the same second. Baserow already has `celery_singleton_backend.py` in `baserow/` — this is a singleton backend that prevents duplicate task execution — but it must be explicitly applied to SLA tasks.

**How to avoid:**
- Apply `celery_singleton` (Baserow already ships `celery_singleton_backend.py`) to the SLA polling task. This uses a Redis lock to ensure only one instance of the periodic task runs at a time.
- Use a database-side idempotency check: before transitioning a card's SLA status, do `UPDATE card SET sla_status='late', sla_status_updated_at=now() WHERE id=? AND sla_status='on_time'` using `UPDATE ... WHERE` with the expected current state (optimistic update). If `rows_affected == 0`, another worker already claimed it — exit silently.
- Keep the polling interval at 1 minute maximum for SLA states. Use a fine-grained `task_routes` to put SLA polling on a dedicated queue separate from general automation tasks so slow automation workflows do not delay SLA evaluations (Baserow already uses queue routing: `queue="automation_workflow"`).
- Log every SLA status transition with the worker ID and timestamp so duplicate transitions are detectable in monitoring.

**Warning signs:**
- Alert emails arriving twice for the same card.
- Audit log showing two `sla_status_changed` events within milliseconds of each other.
- SLA status jumping from `on_time` directly to `expired` without passing through `late` or `overdue`.

**Phase to address:** Phase 3 — SLA Governance. Design the SLA polling task with singleton semantics and optimistic update from day one. Do not add de-duplication as a retrofit.

---

### Pitfall 5: Breaking Existing Tests and Migrations With the New `pipe` App Module

**What goes wrong:**
Adding a new Django app (`pipe`) that has foreign keys to core Baserow models (`Application`, `Table`, `Field`, `User`) and introduces migrations that depend on `database` migrations creates a migration dependency graph that slows down `makemigrations`, breaks `migrate --run-syncdb` in tests, and causes `InconsistentMigrationHistory` errors when the new app is installed in an existing Baserow instance that already has 200+ database migrations applied. Separately, any test that imports from `baserow.contrib.pipe` without proper `@pytest.mark.django_db` marks or missing `settings.INSTALLED_APPS` entries fails with import errors or missing ContentType errors.

**Why it happens:**
Baserow's `database` app has 204 migrations (`0001` through `0204`). Any new app that references `database` models in FK fields must declare `dependencies = [("database", "0204_...")]` in its initial migration. If the new app's migrations are numbered and a developer runs `makemigrations` without explicitly setting the dependency, Django auto-detects it at the wrong migration number (whichever was current at development time), causing inconsistencies when the app is installed on a production instance that has a different migration head. Additionally, the Baserow test suite has tests that iterate over `application_type_registry.get_all()` — a new app type that isn't registered in the test `INSTALLED_APPS` causes these to silently skip the new type.

**How to avoid:**
- Name the initial migration `0001_initial.py` and explicitly pin the dependency to the latest migration of each depended-upon app at the time of writing: `dependencies = [("database", "0204_add_row_exists_not_trashed_function"), ("core", "0113_...")]`.
- Add `baserow.contrib.pipe` to a dedicated `conftest.py` fixture that also registers `PipeApplicationType` in `application_type_registry` for tests — do not rely on Django's `AppConfig.ready()` alone in the test environment.
- Run `python manage.py migrate --check` in CI against a fresh database and against a Baserow production dump (anonymized) to detect dependency conflicts before merging.
- Never create migrations that reference `database.Table` or `database.Field` by model class — use string references (`"database.Table"`) in `ForeignKey` definitions to avoid circular import issues at migration time.
- Test the `pipe` app's migrations in isolation: create a separate CI step that creates a blank database, installs only the `pipe` app, runs its migrations, then installs Baserow, then runs `showmigrations --plan` to verify no conflicts.

**Warning signs:**
- `django.db.migrations.exceptions.InconsistentMigrationHistory` on a fresh install.
- `ContentType matching query does not exist` during `PipeApplicationType` resolution.
- Tests that test `application_type_registry.get_all()` returning the wrong count.

**Phase to address:** Phase 1 — Project Setup & App Skeleton. Define migration strategy and dependency pinning before writing any model. Add CI migration check step immediately.

---

### Pitfall 6: Pipe Permission Model Incomplete — Cards Accessible to Users Without Phase-Level Rights

**What goes wrong:**
The new `Pipe` application type registers at the workspace level but card-level and phase-level permission checks are not wired into Baserow's `ObjectScopeType` + `OperationType` + `PermissionManagerType` chain. This means a workspace `Editor` can read and write cards in a Pipe even if the phase requires `Manager` role or specific phase-level assignment. The enterprise `RolePermissionManagerType` (in `baserow_enterprise/role/permission_manager.py`) only evaluates permissions for scope types it knows about. New scope types for `Pipe`, `Phase`, and `Card` must be registered in `object_scope_type_registry` and the enterprise role's `default_roles.py` must include `PipeOperationType` entries — or the RBAC check silently falls through to a permissive default.

**Why it happens:**
Baserow's permission system is permission-manager-chain based. Each manager in the chain can return `ALLOW`, `DENY`, or `PASS` (pass to the next manager). The `automation` app's `object_scopes.py` shows the required pattern: `AutomationObjectScopeType.get_parent_scope()` returns `application`, which in turn returns `workspace`. Any new scope type that does not correctly implement `get_parent_scope()` and `get_filter_for_scope_type()` will cause `TypeError: The given type is not handled.` at runtime — but only when a user whose role assignment touches that scope is active. In tests with superusers or workspace admins, all permission checks pass unconditionally, masking the missing scope registrations.

**How to avoid:**
- Create `PipeObjectScopeType`, `PhaseObjectScopeType`, and `CardObjectScopeType` from the start. Model them on `AutomationObjectScopeType` — the parent chain must be: `Card → Phase → Pipe → Application → Workspace`.
- Register corresponding `OperationType` classes for every API action: `list.pipe.cards`, `create.pipe.card`, `update.pipe.card.phase`, `delete.pipe.card`, etc.
- Add these operation types to `enterprise/backend/src/baserow_enterprise/role/default_roles.py` under the appropriate roles (Editor, Builder, Admin, etc.) to ensure RBAC checks work for enterprise-licensed workspaces.
- Write integration tests that create a workspace with two users — one with `Viewer` role and one with `Editor` role — and assert that `Viewer` cannot transition a card but `Editor` can.
- Test with enterprise license enabled and with only the basic permission manager. Both paths must be exercised.

**Warning signs:**
- All permission tests pass with `AdminUser` or `workspace_admin` fixtures.
- No test fixture creates a `RoleAssignment` for a non-admin user targeting a `Pipe` or `Card` scope.
- `TypeError: The given type is not handled.` in production with a specific user role combination.

**Phase to address:** Phase 2 — Pipe Core Models. Register scope types and operation types before any API endpoint is written. Permission checks cannot be retrofitted without touching every existing endpoint.

---

### Pitfall 7: Workflow Events Firing Into Existing Automation System Cause Infinite Loops

**What goes wrong:**
A Pipe automation is configured: "When card enters Phase B, update a field on the card." The `LocalBaserowUpdateRowActionNode` fires, which itself emits a `rows_updated` signal. The existing `LocalBaserowRowsUpdatedTriggerNode` picks up this signal and, if another automation is listening to row updates on the Pipe's underlying table, fires again. The chain does not self-terminate because Baserow's current automation system does not track "this event was caused by an automation" and does not apply a recursion depth limit for row-update cascades.

**Why it happens:**
Baserow's automation triggers (`LocalBaserowRowsCreatedTriggerNode`, `LocalBaserowRowsUpdatedTriggerNode`) listen to Django signals (`rows_created`, `rows_updated`) emitted by the row handler. Phase transition logic that updates card fields will emit these same signals. The existing automation system does not distinguish between user-initiated and automation-initiated row updates. Looking at `automation/workflows/tasks.py`, the task has `atomic_with_retry_on_deadlock()` but no recursion guard.

**How to avoid:**
- Use a thread-local or context-variable flag `_automation_in_progress` before firing any row-update signal from within a phase transition. The existing `LocalBaserowRowsUpdatedTriggerNode` should skip firing when this flag is set.
- Alternatively, introduce a `trigger_source` field in the signal payload. Phase-transition-initiated updates carry `trigger_source="pipe_transition"`. The automation trigger node skips processing if `trigger_source` matches a defined exclusion list.
- For phase-transition automations (the new `OnCardEntersPhaseTrigger`), implement them as first-class trigger nodes in the automation registry so they do not go through the generic row-update path. This is the cleaner architectural separation.
- Cap automation chain depth at 5 levels with a counter stored in the Celery task chain. Log and surface this as an automation error rather than silently dropping it.

**Warning signs:**
- CPU usage spiking when a specific card enters a phase.
- Celery queue depth growing unboundedly after a phase transition.
- `AutomationWorkflowHistory` table accumulating thousands of records per minute.

**Phase to address:** Phase 4 — Phase Transition Automations. The trigger node design must include loop detection before any automation is connected to card field updates.

---

### Pitfall 8: Kanban View N+1 Queries — Phase Card Counts and SLA Status Loaded Individually Per Card

**What goes wrong:**
The Pipe Kanban view loads all phases and then, for each card in each phase, makes a separate query to fetch: (1) assignee user details, (2) current SLA status, (3) overdue time remaining, and (4) connector field linked records. With 10 phases × 100 cards = 1,000 cards, this generates 3,000–4,000 queries per Kanban page load. Response times exceed 10 seconds and the database CPU spikes to 100%.

**Why it happens:**
Developers building the card list API return a `Card` queryset, then serialize it using DRF serializers that access related models (`card.assignee.email`, `card.current_phase.sla_deadline`, `card.connector_field_value`) inside the serializer's `to_representation()`. Each access triggers a lazy-load query. This mirrors a classic N+1 problem except at the Kanban scale it is immediately catastrophic — not just slow.

**How to avoid:**
- The Kanban endpoint must use a single annotated queryset: `Card.objects.filter(phase__pipe_id=pipe_id).select_related('current_phase', 'assignee').annotate(sla_remaining=ExpressionWrapper(F('sla_deadline') - Now(), output_field=DurationField()), is_overdue=Case(When(sla_deadline__lt=Now(), then=True), default=False, output_field=BooleanField()))`.
- Use `prefetch_related` for M2M connector field values.
- Load card counts per phase in a single `Phase.objects.annotate(card_count=Count('cards'))` query, not in the card serializer.
- Add `django-debug-toolbar` or `nplusone` to development dependencies and add a CI check that fails if any Kanban endpoint generates more than N+5 queries (where N is the number of phases).
- Enforce pagination on the Kanban endpoint (max 50 cards per phase column per page) from the first implementation. Do not build an unpaginated endpoint and add pagination later — it will break the frontend.

**Warning signs:**
- Local development works fine with 5-card sample data but staging with 50-card datasets times out.
- `django-debug-toolbar` showing 100+ queries on the Kanban page.
- Database `pg_stat_activity` showing many identical single-row SELECT queries.

**Phase to address:** Phase 5 — Kanban View. Define the queryset structure and annotation plan before writing the serializer. Write a performance test with 500 cards across 10 phases as part of the phase acceptance criteria.

---

### Pitfall 9: Export/Import and Snapshot System Unaware of Pipe App Type

**What goes wrong:**
Baserow's workspace export/import system calls `application_type.export_serialized()` and `application_type.import_serialized()` for every application in the workspace. A `PipeApplicationType` that does not implement these methods causes the export to silently skip the Pipe or raise an unhandled exception mid-export, corrupting the export file. The snapshot system (used for workspace backup) has the same gap. Additionally, `DuplicateApplicationJobType` (visible in Baserow's automation) requires an `export_serialized`/`import_serialized` round-trip — any missing FK references for `Phase`, `Card`, or `SLA config` during import will raise `IntegrityError` with cryptic FK violation messages.

**Why it happens:**
The `AutomationApplicationType` (in `automation/application_types.py`) shows the expected pattern: override `export_serialized` and `import_serialized` with full object graph traversal. New application types that only implement `init_application` and skip serialization are silently incomplete — Baserow's `ApplicationType` base class has a default `export_serialized` that only exports the `Application` record, not child objects (Pipes, Phases, Cards, SLA configs).

**How to avoid:**
- Implement `export_serialized` and `import_serialized` for `PipeApplicationType` in the same phase that models are created. Use `AutomationApplicationType` as the exact template.
- Include `id_mapping` support in `import_serialized` so that cross-application references (e.g., a connector field linking to a `Database` table row) resolve correctly when the target application has a new ID in the import workspace.
- Write an end-to-end test: create a Pipe with 3 phases, 5 cards with SLA configs, export the workspace, import it into a fresh workspace, and assert all IDs, phases, cards, and SLA deadlines are preserved correctly (or correctly recalculated for relative deadlines).
- Test the "duplicate application" flow specifically — it uses the same serialization path and is how users clone a Pipe template.

**Warning signs:**
- Workspace export completes without error but Pipe data is absent from the ZIP.
- `IntegrityError: FK constraint failed on phase_id` during import.
- Duplicated Pipe missing all its phases.

**Phase to address:** Phase 2 — Pipe Core Models. Export/import must be implemented alongside the models, not as a follow-up. Missing this will block enterprise customers who rely on workspace backups.

---

### Pitfall 10: Undo/Redo System Cannot Undo Phase Transitions (Side Effects Problem)

**What goes wrong:**
Baserow's `UndoableActionType` system (in `core/action/registries.py`) assumes that `undo()` is the exact inverse of `do()`. For phase transitions, "undo" means: (1) revert `current_phase_id` to the previous phase, (2) reverse the SLA clock (restore the previous phase's remaining time), (3) undo any auto-triggered automation actions that ran on entry to the target phase, and (4) reverse any field changes enforced by the destination phase's required-field rules. Steps 3 and 4 are impossible to reliably reverse — an automation may have sent an email, created a row in another table, or called an external HTTP endpoint. Attempting to register phase transitions as `UndoableActionType` and then not implementing steps 3-4 results in a data-inconsistency state where the card is back in Phase A but an email was already sent announcing it was in Phase B.

**Why it happens:**
Baserow registers all workspace-level operations as `UndoableActionType` (visible in `core/actions.py`). Developers building the phase transition API endpoint copy this pattern. The problem is that workflow state transitions are side-effectful and irreversible by nature. Undo is not the same as "go back" in a workflow context.

**How to avoid:**
- Do NOT register phase transition actions as `UndoableActionType`. Register them as `ActionType` (not `UndoableActionType`) so the Ctrl+Z undo queue is not affected.
- Implement "move card back to phase" as a distinct explicit action (a separate API endpoint the user must deliberately trigger), not an undo. This makes the intent clear and creates a new audit log entry.
- Document this decision in the `PipeApplicationType` code with a comment explaining why phase transitions are excluded from the undo system.
- The start-form card creation IS undoable (before any automation fires) — use `UndoableActionType` for card creation and card deletion, but not for phase transitions or SLA changes.

**Warning signs:**
- Phase transition registered in `action_type_registry` as a subclass of `UndoableActionType`.
- `undo()` method body reverting `current_phase_id` without any handling for triggered automations.
- No test verifying that pressing Ctrl+Z after a phase transition does not corrupt SLA timers.

**Phase to address:** Phase 2 — Pipe Core Models. Decide the undo/redo boundary before writing any action handlers.

---

## Technical Debt Patterns

Shortcuts that seem reasonable but create long-term problems.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Store SLA deadline as a local-timezone datetime | Readable in DB queries | Wrong after timezone change or DST; requires migration to fix | Never |
| Use `AutonumberFieldType` for Card IDs instead of a dedicated model | Saves a model | No control over Card ID format; breaks when Table is used for other purposes | Never |
| Reuse `database.Table` model for Pipe phases directly | Zero new models | Phase semantics (order, SLA config, required fields) leak into Table model; breaks existing Table APIs | Never |
| Hardcode business-hours as 9am–6pm UTC | Simplest implementation | Breaks for any non-UTC workspace; cannot support international clients | Only for MVP internal demos, never for production |
| Skip implementing `get_search_expression` for new field types | Faster initial dev | Fields are invisible to Baserow's full-text search; users file bugs | Never |
| Use `post_save` Django signals for SLA deadline recalculation | Simple hookup | Signals fire inside transactions, slow down every card save, cause issues with bulk imports | Never; use Celery task dispatched after transaction commit |
| Use Python `bool` flag `is_final_phase` instead of a proper terminal-state model | Simple | Cannot model multiple terminal states (approved, rejected); requires migration | Acceptable for v1.0 single-terminal-state MVP only |
| Poll for SLA expiry every 1 minute using a naive `SELECT *` | Easy to implement | Full table scan on `card` table as data grows; misses the 1-minute precision window | Only with a proper index on `sla_deadline` + `sla_status` |

---

## Integration Gotchas

Common mistakes when connecting to the existing Baserow systems.

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Baserow Automation (trigger nodes) | Emitting `rows_updated` signal from phase transition causes infinite loop in existing `LocalBaserowRowsUpdatedTriggerNode` | Add recursion guard via context variable; use first-class `OnCardEntersPhaseTriggerNode` that bypasses generic row signals |
| Enterprise RBAC | Registering Pipe-level operations without adding them to `default_roles.py` causes silent permission bypass | Add all new `OperationType` classes to the enterprise `default_roles.py` table under the appropriate roles before writing API endpoints |
| WebSocket Real-Time | Using Django signals directly in the phase transition handler blocks the HTTP response until WS broadcast completes | Use Baserow's existing pattern: emit WS signal via Celery task (see `automation/nodes/ws/signals.py`) |
| Baserow Export/Import ZIP | Forgetting `id_mapping` in `import_serialized` causes FK violations when connector fields reference cross-application rows | Study `AutomationApplicationType.import_serialized` — it demonstrates the full `id_mapping` pattern |
| Celery task routing | Putting SLA polling tasks on the default queue mixes with slow automation tasks | Route to a dedicated `pipe_sla` queue separate from `automation_workflow` |
| Baserow formula engine | New field types that return `None` from `get_search_expression` silently break formulas referencing them | Always implement `get_search_expression`; return `Value("")` at minimum |
| Django `contenttypes` framework | Adding `PipeApplicationType` via `AppConfig.ready()` without registering the ContentType causes `get_for_model()` failures in tests | Ensure `migrate` runs before tests; use `post_migrate` signal to register ContentTypes if needed |

---

## Performance Traps

Patterns that work at small scale but fail as usage grows.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Unindexed `sla_deadline` on `Card` table | SLA poller takes 30+ seconds per poll, DB CPU at 100% | Add composite index `(sla_deadline, sla_status)` at migration time | At ~10,000 active cards |
| Storing card audit trail as a JSON blob in the `Card` row | Fast writes, but reading full history requires deserializing entire blob | Use a separate `CardEvent` table with one row per event, indexed by `(card_id, created_at)` | At ~500 events per card |
| Loading all cards in all phases for Kanban without pagination | Works with 20 cards, 200ms | At 500 cards per pipe: 15+ second page load, mobile unusable | At ~100 cards per pipe |
| Recalculating all active SLA statuses in-process during each card API call | No async complexity | Adds 50–200ms per card API call; collapses under concurrent users | At ~50 concurrent users |
| Calling `permission_manager.check_permissions()` inside a loop over cards | Correct but slow | Batch permission check using `filter_queryset_by_permissions` | At ~20 cards per request |
| Using Django ORM `F()` expressions for business-hours arithmetic | Works for simple calendar math | Business-hours calculation requires Python-side logic; F() cannot conditionally skip weekends | First test with a weekend-spanning SLA |

---

## Security Mistakes

Domain-specific security issues beyond general web security.

| Mistake | Risk | Prevention |
|---------|------|------------|
| Card `connector` field referencing a `Table` the user has no access to leaks data via field value resolution | Data exfiltration across workspace boundaries | Check permission on the target Table's workspace before resolving connector field values; deny if user lacks `read` access |
| Phase-transition API endpoint does not re-validate required fields server-side (trusts frontend) | User can forge API call to skip required fields and advance card to next phase | Required-field validation must happen in the `transition_card_phase()` handler, not only in the form renderer |
| `AssigneeSelectFieldType` resolves user emails without checking workspace membership | Leaks workspace member emails to non-member users | Limit assignee options to users who are members of the card's workspace |
| SLA calculation uses user-provided timezone string without validation | Malformed timezone string causes `ZoneInfo` to raise `ZoneInfoNotFoundError` revealing internal error details | Validate timezone against `zoneinfo.available_timezones()` at workspace settings save time; reject unknown values |
| Bulk card import (CSV/ZIP) does not enforce SLA phase rules | Users bypass SLA enforcement by importing cards directly into advanced phases | Bulk import of cards in a Pipe must still invoke `transition_card_phase()` with all its guards, not `Card.objects.bulk_create()` |
| Card history endpoint exposes all historical field values without field-level permission check | Users with read-only access see values from fields they should not see (enterprise field-permissions feature) | Apply `FieldPermissionsPermissionManager` to the card event endpoint the same way it is applied to row history |

---

## UX Pitfalls

Common user experience mistakes in this domain.

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| SLA timer shows remaining time in UTC instead of workspace timezone | Users calculate wrong deadlines; miss SLAs | Always render SLA deadlines in the workspace's configured timezone; show timezone abbreviation in the UI |
| "Move card to phase" is not confirmed when required fields are missing | User clicks "advance" and gets a generic validation error with no guidance | Show which required fields are missing before the transition attempt; highlight the empty fields inline |
| Kanban column does not show SLA status badge | Users cannot tell which cards are late without opening each card | Add a color-coded SLA badge (green/yellow/red) to each Kanban card tile |
| Phase order is not visually obvious in the Kanban view | Users do not know which direction cards flow | Show phase numbers or sequence arrows between columns |
| Card creation via Start Form does not give the user a link to the created card | User submits form, sees success message, and cannot find their card | Return card URL in the success response; show "View your submission" link |
| Automation trigger errors are silent | Users configure an automation on phase entry, it fails, and they never know | Surface `AutomationWorkflowHistory` errors in the Pipe admin UI per-card, not just in the global automation history panel |

---

## "Looks Done But Isn't" Checklist

Things that appear complete but are missing critical pieces.

- [ ] **SLA Business Hours:** Implemented for simple cases — verify DST transition edge cases with tests using `America/Sao_Paulo` and `Europe/London` timezones covering the spring-forward and fall-back dates.
- [ ] **Phase Transition API:** Returns 200 OK — verify that concurrent requests to the same endpoint for the same card are serialized by the `SELECT FOR UPDATE` lock and the second request returns a 409 conflict, not a duplicate transition.
- [ ] **New Field Types:** Render correctly in the grid view — verify that export (CSV, JSON), import, formula reference, search indexing, and field conversion (to/from Text) all work correctly.
- [ ] **Pipe Permission Checks:** Pass for admin user — verify that a `Viewer` role user is denied `create.pipe.card` and `update.pipe.card.phase`, that the denial is a 403 (not a 500), and that the enterprise `RolePermissionManagerType` evaluates `PipeOperationType` correctly.
- [ ] **Automation Triggers on Phase Entry:** Fire once — verify that a card entering Phase B does not cause the automation to re-fire if the action inside the automation updates a field on the same card.
- [ ] **Export/Import Round-trip:** Workspace exports cleanly — verify that a workspace containing a Pipe with 3 phases, SLA configs, and 5 cards imports into a fresh workspace with no integrity errors and all SLA deadlines preserved.
- [ ] **Card Audit Trail:** Shows phase transitions — verify that the audit trail also records: required-field values at time of transition, the user who triggered the transition (or "automation" if system-triggered), and the SLA status at that moment.
- [ ] **Kanban Pagination:** Shows first page — verify that requesting page 2 works, that total card count is returned in response headers, and that the page size is enforced server-side (cannot be set to `limit=99999`).

---

## Recovery Strategies

When pitfalls occur despite prevention, how to recover.

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| SLA deadlines stored in local timezone (wrong) | HIGH | Data migration: for each Card, convert `sla_deadline` from the workspace timezone to UTC using the stored `workspace.timezone`; requires a RunPython migration with timezone-aware conversion; audit and manually fix cards near DST boundaries |
| Duplicate phase transitions already written to audit log | MEDIUM | Deduplication migration: identify pairs of `CardEvent(type='phase_transition', card_id=X, created_at within 1 second)` and delete the duplicate; notify affected card owners |
| New field type registered without `get_search_expression` — search broken in production | MEDIUM | Hot-patch: deploy `get_search_expression` implementation; trigger re-index via `UpdateSearchVectorFieldsJob` task for affected tables |
| Automation infinite loop fills Celery queue | HIGH | Emergency: disable the triggering automation via DB UPDATE; drain the `automation_workflow` queue; add `is_automation_initiated` guard; redeploy; re-enable automation |
| Missing `export_serialized` in PipeApplicationType — backups corrupt | HIGH | Cannot recover lost backups; add `export_serialized` implementation; create a new full workspace export; no automated recovery for already-exported backups missing Pipe data |
| Race condition caused duplicate card transition states | MEDIUM | Audit `CardEvent` table for cards with two `phase_transition` events pointing to different phases with overlapping timestamps; manually set correct `current_phase_id`; add `select_for_update` retroactively |

---

## Pitfall-to-Phase Mapping

How roadmap phases should address these pitfalls.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| SLA DST/timezone calculation errors | Phase 3 — SLA Governance | Unit test suite with DST edge cases; CI runs in `TZ=America/Sao_Paulo` |
| Phase transition race condition | Phase 2 — Pipe Core Models | Concurrent request integration test; verify `select_for_update` in transaction |
| New field type interface incompleteness | Phase 1 — New Field Types | Parametrized test suite identical to existing field type tests |
| Celery beat duplicate SLA polling | Phase 3 — SLA Governance | Deploy two beat workers in staging; verify no duplicate audit events |
| Migration dependency conflicts | Phase 1 — App Setup | CI runs `migrate --check` from scratch and from production dump |
| Permission model incomplete for Pipe scopes | Phase 2 — Pipe Core Models | Integration test with `Viewer` role denied; enterprise RBAC test |
| Automation infinite loop | Phase 4 — Phase Transition Automations | Test automation that updates card field; verify no re-trigger |
| Kanban N+1 query performance | Phase 5 — Kanban View | Performance test with 500 cards; query count assertion in CI |
| Export/Import system missing Pipe data | Phase 2 — Pipe Core Models | Round-trip export/import test; verify no FK violations |
| Undo/redo breaking workflow state | Phase 2 — Pipe Core Models | Verify phase transitions are NOT in `UndoableActionType` registry |

---

## Sources

- Baserow codebase inspection: `backend/src/baserow/contrib/automation/` — automation architecture patterns, task queue design, history model
- Baserow codebase inspection: `backend/src/baserow/contrib/database/fields/field_types.py` (7,505 lines) — existing 28 field types, interface requirements
- Baserow codebase inspection: `enterprise/backend/src/baserow_enterprise/role/permission_manager.py` — RBAC scope chain, enterprise permission evaluation
- Baserow codebase inspection: `backend/src/baserow/ws/consumers.py` — WebSocket page subscription pattern
- Baserow community: [Extending native field types in plugins](https://community.baserow.io/t/possibility-to-extend-native-field-type-with-a-plugin/3021/6) — field type registry limitation: direct model class usage instead of registry
- [Solving Django race conditions with select_for_update](https://www.youssefm.com/posts/solving-django-race-conditions) — optimistic locking vs. pessimistic locking trade-offs
- [django-fsm ConcurrentTransitionMixin](https://github.com/django-commons/django-fsm-2) — optimistic locking pattern for state transitions
- [Distributed Scheduling Gone Wrong: The Celery Beat Trap](https://medium.com/@sudarshaano/distributed-scheduling-gone-wrong-the-celery-beat-trap-and-how-we-escaped-85c7e53828f6) — multi-instance beat scheduler race conditions
- [SLA Warning/Failure Times Incorrect in Dynamics 365](https://learn.microsoft.com/en-us/troubleshoot/dynamics-365/customer-service/service-level-agreements/warning-failure-times-incorrect-sla) — real-world DST SLA failure in production system
- [pytz DST normalization documentation](https://pythonhosted.org/pytz/) — `localize()` + `normalize()` requirement for DST-crossing arithmetic
- [Django Polymorphic migration guide](https://django-polymorphic.readthedocs.io/en/stable/migrating.html) — ContentType population in data migrations
- [Authorization pitfalls in permission model design](https://authzed.com/learn/authorization-pitfalls) — resource-scoped permission scope chain design
- [Netflix Maestro: 100x faster workflow engine](https://netflixtechblog.com/100x-faster-how-we-supercharged-netflix-maestros-workflow-engine-028e9637f041) — transactional outbox pattern, write amplification trade-offs
- [Event Sourcing vs Audit Log — Kurrent](https://www.kurrent.io/blog/event-sourcing-audit) — audit trail architecture decisions
- [Pipefy Phase SLA community thread](https://community.pipefy.com/ideas/product-improvement-phase-sla-delayed-card-using-working-days-2720) — real-world Pipefy SLA feature request confirming business-days calculation is complex

---
*Pitfalls research for: Workflow Engine (Pipefy-style Pipe) added to Baserow no-code platform*
*Researched: 2026-02-25*
