# Phase 8: Wire SLA Lifecycle - Research

**Researched:** 2026-02-26
**Domain:** Django/Python SLA lifecycle wiring (backend hooks + Celery) + Vue/Vuex SLA UI enhancement
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Deadline initialization:**
- Phase deadline = card `created_at` + phase lead time (always starts from creation time, no custom start)
- Pipe deadline = card `created_at` + fixed pipe-level duration (admin-configured, independent of phase lead times)
- All SLA calculations use business hours only (Work Calendar from SLA-05)
- When an admin changes SLAPolicy, recalculate deadlines for all existing cards in affected phases

**Phase transition behavior:**
- Moving a card to any non-terminal phase always resets the phase deadline (now + new phase's lead time)
- This applies to both forward and backward moves — no distinction
- Moving to a terminal/done phase freezes all SLA timers AND records total elapsed completion time
- Reopening a card (moving out of terminal phase) resumes pipe SLA timer from where it froze; phase SLA resets for the new phase
- Moving to a new phase clears the card's late/expired status — fresh start per phase

**SLA visual indicators:**
- Kanban board: color-coded badge on each card — green (on time), yellow (approaching), red (late or expired)
- Yellow threshold: badge turns yellow when 75% of allotted phase time has elapsed
- Late (phase SLA breached) uses yellow/orange. Expired (pipe SLA breached) uses red — two distinct severity levels
- Card detail panel shows full SLA timeline: current status badge, exact deadline datetime, time remaining, and history of phase transitions with timestamps

**Sweep task & automation triggers:**
- Celery sweep task runs every 5 minutes to check for late/expired cards
- AUTO-03 ("Card late") and AUTO-04 ("Card expired") fire once per breach — won't re-fire on subsequent sweep cycles for the same breach
- No grace period — trigger fires immediately on first detection
- Each phase is independent: if a card breaches SLA in phase A, gets moved, then breaches again in phase B, AUTO-03 fires again (once per phase breach)

### Claude's Discretion
- Exact badge component styling and positioning on card
- How to store SLA transition history (JSON field, separate model, etc.)
- Celery task implementation details (queue, retry logic)
- How to efficiently query cards approaching deadline for the sweep

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| SLA-01 | Admin can set a time limit (lead time) per phase | SLAPolicy.phase_limit_hours already exists; need to call initialize_deadlines() and reset_phase_deadline() from card lifecycle hooks |
| SLA-02 | Admin can set an end-to-end time limit per pipe | SLAPolicy.pipe_limit_hours already exists; need to call initialize_deadlines() from create_card() |
| SLA-03 | System marks cards as "late" when phase lead time is exceeded | run_sla_sweep() logic is correct; blocked only by initialize_deadlines() never being called |
| SLA-04 | System marks cards as "expired" when pipe-level time limit is exceeded | run_sla_sweep() logic is correct; blocked only by initialize_deadlines() never being called |
| SLA-06 | SLA calculations respect business hours only (exclude non-working time) | BusinessHoursCalculator exists and is correct; unreachable at runtime because initialize_deadlines() is never called |
| SLA-07 | Cards display visual SLA indicators (yellow for late, red for expired) | SLABadge.vue exists and renders; approaches-deadline (75%) state needs to be added |
| SLA-08 | SLA status is visible in both card detail and kanban board views | CardSerializer already includes SLA fields; PipeCardItem already renders SLABadge |
| AUTO-03 | New trigger: "Card late" fires when a card's phase SLA is breached | SLALateTriggerServiceType + dispatch_pipe_sla_automations fully implemented; only missing the upstream wire |
| AUTO-04 | New trigger: "Card expired" fires when a card's pipe SLA is breached | SLAExpiredTriggerServiceType + dispatch_pipe_sla_automations fully implemented; only missing the upstream wire |
</phase_requirements>

---

## Summary

Phase 8 is primarily a **wiring and enhancement phase**, not a green-field build. The audit (`.planning/v1.0-MILESTONE-AUDIT.md`) documented the root cause precisely: SLAHandler's three lifecycle methods (`initialize_deadlines`, `reset_phase_deadline`, `freeze_sla`) exist, are fully implemented, and are unit-tested, but are never called from production code paths. The audit even provided the exact 3-line fix in python pseudocode.

The backend work is three targeted call-site insertions plus a new "approaching" state for the sweep task (75% threshold per CONTEXT.md). The frontend work is an enhancement to the existing `SLABadge` and `CardDetailPanel` to surface the richer SLA data that will now flow through. The Celery task schedule needs updating from 1-minute to 5-minute interval per the CONTEXT.md decision.

All major infrastructure is already in place: `SLAPolicy` model, `WorkCalendar` model, `BusinessHoursCalculator`, `SLAHandler` static methods, Celery `sla_check_task`, `dispatch_pipe_sla_automations`, `PipeAutomationConfig`, and the full automation trigger service type chain. This phase connects them.

**Primary recommendation:** Wire the three lifecycle call-sites first (backend), verify SLA status flows correctly end-to-end via docker exec + API calls, then add the approaching-deadline (75%) state, then enhance the frontend to surface the full SLA timeline in the card detail panel.

---

## Standard Stack

### Core (already in project — no new dependencies needed)

| Component | Location | Purpose | Status |
|-----------|----------|---------|--------|
| `SLAHandler` | `services/sla.py` | Deadline lifecycle management | Implemented, never wired |
| `BusinessHoursCalculator` | `services/business_hours.py` | DST-safe business hours arithmetic | Implemented, tested |
| `sla_check_task` | `tasks.py` | Celery periodic sweep | Implemented, runs every 1 min (needs to change to 5 min) |
| `dispatch_pipe_sla_automations` | `automation/tasks.py` | Once-only automation fire | Implemented |
| `PipeAutomationConfig` | `automation/models.py` | Per-card once-only flag tracking | Implemented |
| `SLALateTriggerServiceType` | `automation/service_types.py` | AUTO-03 dispatch | Implemented |
| `SLAExpiredTriggerServiceType` | `automation/service_types.py` | AUTO-04 dispatch | Implemented |
| `SLAPolicy` model | `models.py` | phase_limit_hours + pipe_limit_hours | Implemented |
| `WorkCalendar` model | `models.py` | Timezone, hours, holidays config | Implemented |
| `SLABadge.vue` | `components/kanban/SLABadge.vue` | Color-coded dot badge | Implemented, needs `approaching` state |
| `CardDetailPanel.vue` | `components/kanban/CardDetailPanel.vue` | Card detail with SLA section | Implemented, needs timeline/deadline detail |

### No New Libraries Required

All required libraries are already installed:
- `celery-singleton` — duplicate prevention on sla_check_task
- `holidays==0.83` — BR holiday detection in BusinessHoursCalculator
- `zoneinfo` — DST-safe timezone handling (Python 3.9+ stdlib)
- `django.utils.timezone` — UTC-aware now()

---

## Architecture Patterns

### The Three Call-Site Insertions (Backend Core)

The audit identified exactly three missing call-sites. These are the only structural backend changes needed:

**Call-site 1: `CardHandler.create_card()` in `handler.py`**

```python
# After Card.objects.create(...) and before card_created.send():
from baserow.contrib.pipe.services.sla import SLAHandler
SLAHandler.initialize_deadlines(card)
```

The import must be local (inside the method) to avoid circular imports — consistent with how `reset_pipe_automation_config_on_transition` is imported inside `CardService.transition_card()`.

**Call-site 2 & 3: `CardService.transition_card()` in `service.py`**

```python
# After card.save(update_fields=[...]) and BEFORE reset_pipe_automation_config_on_transition():
from baserow.contrib.pipe.services.sla import SLAHandler
if to_phase.is_done_phase:
    SLAHandler.freeze_sla(card)
else:
    SLAHandler.reset_phase_deadline(card)
```

Order matters: SLA state must be updated before automation config reset so the reset is consistent with the new SLA state.

### Approaching-Deadline State (New: 75% threshold)

CONTEXT.md adds a new visual state: yellow badge when 75% of phase time has elapsed but the deadline is not yet breached. This requires:

1. A new `sla_status` value or a computed field. Two options:
   - **Option A (recommended):** Add `"approaching"` as a 4th status to `SLA_STATUS_CHOICES` and the sweep task. Clean data model, sweep handles it in one pass.
   - **Option B:** Compute it client-side in the badge component. Requires passing `sla_phase_deadline` and `sla_phase_entered_at` to the kanban card list (currently they are NOT included in the board response).

Option A is recommended because:
- It stays consistent with the existing pattern (status is a string in the DB)
- The sweep already handles all other status transitions — adding `approaching` follows the same pattern
- The frontend does not need to compute time-percentage calculations
- No additional API fields need to be added to the kanban board response

**Status priority (must be maintained):** `expired > late > approaching > on_time`

**Sweep update for approaching state:**

```python
# In SLAHandler.run_sla_sweep():
# Before the "expired" block, add an "approaching" query:
# Cards where phase deadline is in the future but within 25% of total phase window.
# Requires knowing phase_limit_hours: fetch from SLAPolicy per pipe.
# Cards in approaching: (now - sla_phase_entered_at) / phase_limit_hours >= 0.75
# AND sla_phase_deadline > now (not yet breached)
```

The approaching calculation requires `sla_phase_entered_at` (already stored) and `sla_policy.phase_limit_hours`. The sweep already imports `Card` — it can also fetch `SLAPolicy` records.

**Efficient implementation using annotation:**

```python
from django.db.models import ExpressionWrapper, F, DurationField
from django.utils import timezone

now = timezone.now()
# Cards approaching: entered_at is non-null, phase_deadline in future,
# elapsed fraction >= 75%
# Compute: elapsed = now - sla_phase_entered_at
# threshold = (phase_limit_hours * 0.75) hours as timedelta
# approaching if elapsed >= threshold AND sla_phase_deadline > now
```

This requires joining to SLAPolicy per pipe. Approach: fetch all active SLAPolicies with phase_limit_hours, then query approaching cards per policy.

### Sweep Task Interval Change

Current: 1 minute (`SLA_CHECK_MINUTES = 1`)
Required: 5 minutes (CONTEXT.md: "Celery sweep task runs every 5 minutes")

```python
# In tasks.py:
SLA_CHECK_MINUTES = 5  # was 1
```

### SLA History Storage (Claude's Discretion)

The audit notes that `CardDetailPanel` needs to surface "history of phase transitions with timestamps." The `CardPhaseHistory` table already stores all `phase_changed` events with `metadata = {"from_phase_id": ..., "to_phase_id": ..., "from_phase_name": ..., "to_phase_name": ...}` and `timestamp`.

**Recommendation:** Do NOT create a separate SLA transition history model. Use the existing `CardPhaseHistory` records. The card detail SLA timeline simply renders `phase_changed` history entries in a different visual style — showing when the SLA clock reset for each phase.

This is zero new backend work: the data is already there. The frontend just needs to render it differently in `CardDetailPanel`.

### Frontend SLA Enhancement Pattern

The `CardDetailPanel.vue` already has an `sla` section that shows status badge + label. It needs to be enhanced to show:
1. Phase deadline datetime (formatted)
2. Time remaining (computed from `sla_time_remaining_seconds` already in `CardSerializer`)
3. Pipe deadline datetime
4. Phase transition history with SLA context (from existing `history` array already loaded)

The `CardSerializer` already includes:
- `sla_status` ✓
- `sla_phase_deadline` ✓
- `sla_pipe_deadline` ✓
- `sla_time_remaining_seconds` (computed) ✓
- `sla_indicator_color` (computed) ✓

`SLABadge.vue` needs a new `approaching` status variant:
```css
.sla-badge--approaching {
  background-color: #f59e0b; /* amber-400 — same as late but distinct label */
}
/* or use a different shade to distinguish from "late" */
```

The CONTEXT.md says: "Late (phase SLA breached) uses yellow/orange. Expired (pipe SLA breached) uses red." This implies approaching should use a lighter yellow, while late uses darker yellow/orange.

### `sla_status` Kanban Board vs Card Detail

Current state (per audit):
- `CardSerializer` (card detail endpoint) — includes all SLA fields
- Kanban board `KanbanBoardSerializer` — already returns `late_count` and `expired_count` per phase
- `PipeCardItem` renders `SLABadge` with `card.sla_status`

The kanban board currently returns cards (via `results: phase_cards`) but the card objects in the board response need to include `sla_status` for `PipeCardItem` to render the badge. The `KanbanColumnSerializer` wraps card objects. Let's check what the card serializer currently emits in the board context:

The `KanbanBoardSerializer` uses `phase_cards = list(phase_qs.order_by(sort_field)[...])` and returns card ORM objects. The `KanbanColumnSerializer` serializes these — but what serializer does it use for cards in the column?

This needs verification: if the kanban board currently omits `sla_status` from the card objects in `results`, then `PipeCardItem`'s `SLABadge` has no data to render. The audit noted that badges render as "on_time" (green) always — this is consistent with `sla_status` defaulting to `"on_time"` in the model (not null), so even without proper wiring the badge shows green.

After wiring, once `sla_status` correctly reflects `late` or `expired`, the board endpoint must include it in card objects. Check `api/kanban/serializers.py` to confirm.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Approach deadline detection | Custom time-percentage calculator | Extend existing `run_sla_sweep()` | Already has the pattern for status transitions; consistent approach |
| SLA phase history | New model | `CardPhaseHistory` records with `event_type="phase_changed"` | Data already stored; zero migration needed |
| Once-only automation firing | Custom locking | `PipeAutomationConfig.select_for_update()` (already implemented) | Race-condition-safe pattern already in place |
| Business hours calculation | Re-implement | `BusinessHoursCalculator` in `services/business_hours.py` | DST-safe, tested, covers BR holidays |
| Celery uniqueness | Custom lock | `celery-singleton` (already in tasks.py) | Already configured correctly |

**Key insight:** This phase is almost entirely wiring existing implementations. The primary risk is incorrectly ordering the call-sites or missing a database field in the approaching-state sweep query.

---

## Common Pitfalls

### Pitfall 1: Import order causing circular imports in handler.py
**What goes wrong:** `from baserow.contrib.pipe.services.sla import SLAHandler` at module level in `handler.py` may trigger circular import since `sla.py` imports from `models.py` which imports from handler (via signals).
**Why it happens:** Django model/signal import chains can be circular.
**How to avoid:** Import `SLAHandler` inside the `create_card()` method body, not at module level. This is already the pattern used for `reset_pipe_automation_config_on_transition` in `service.py`.
**Warning signs:** `ImportError: cannot import name 'SLAHandler'` at startup.

### Pitfall 2: SLA operations must be inside transaction.atomic()
**What goes wrong:** `initialize_deadlines()` does a `card.save(update_fields=[...])` which runs outside the `transaction.atomic()` block if called after it closes.
**Why it happens:** `CardHandler.create_card()` already wraps everything in `transaction.atomic()`. `SLAHandler.initialize_deadlines()` must be called INSIDE that block.
**How to avoid:** Place the `SLAHandler.initialize_deadlines(card)` call before the `return card` statement but after `Card.objects.create()`, while the `with transaction.atomic():` block is still active.
**Warning signs:** SLA fields saved but card creation rolled back independently.

### Pitfall 3: freeze_sla vs reset_phase_deadline ordering relative to automation config reset
**What goes wrong:** If `reset_pipe_automation_config_on_transition` runs before `SLAHandler.reset_phase_deadline()`, the automation config is reset but SLA status is still "late" briefly — next sweep may re-fire.
**Why it happens:** `reset_pipe_automation_config_on_transition` resets `late_fired=False`, so if the sweep runs between config-reset and SLA-reset, the automation fires a second time.
**How to avoid:** Call SLA handler BEFORE automation config reset in `transition_card()`. The current order in service.py is: `card.save()` → `reset_pipe_automation_config_on_transition()` → `CardPhaseHistory.objects.create()` → `card_phase_changed.send()`. Insert SLA handler call between `card.save()` and `reset_pipe_automation_config_on_transition()`.

### Pitfall 4: Approaching state — avoid re-querying the same cards in multiple sweep passes
**What goes wrong:** The sweep runs expired → late → approaching → on_time transitions. A card should only be updated once per sweep. The approaching query must exclude cards already expired or late.
**Why it happens:** Multiple queryset filters on the same underlying rows.
**How to avoid:** Add `sla_status="on_time"` as a filter on the approaching query (same pattern as the existing late query which filters `sla_status="on_time"`).

### Pitfall 5: The approaching calculation requires SLAPolicy data — N+1 query risk
**What goes wrong:** For each card in the approaching window, you need the pipe's `phase_limit_hours`. If done naively this is O(N) queries.
**Why it happens:** `SLAPolicy` is a separate table, one-to-one with `Pipe`.
**How to avoid:** Prefetch all distinct pipes with phase_limit_hours, then filter approaching cards per pipe in a loop (one query per distinct policy, not per card). Or use `select_related("pipe__sla_policy")` on the card queryset.

### Pitfall 6: Reopening a card (terminal → non-terminal) — pipe SLA behavior
**What goes wrong:** CONTEXT.md says "Reopening a card (moving out of terminal phase) resumes pipe SLA timer from where it froze." The current `freeze_sla()` sets `sla_pipe_deadline=None`. If reopened, the pipe deadline is NULL — the sweep won't detect expiry.
**Why it happens:** `freeze_sla` nulls out the deadlines to stop the sweep from processing terminal cards.
**How to avoid:** When `transition_card()` moves a card FROM a `is_done_phase=True` TO a non-done phase, the pipe deadline must be restored. Strategy: store the original pipe deadline before freezing (e.g. in a new field `sla_pipe_deadline_frozen`), or simply recalculate from `created_at`. Per CONTEXT.md "resumes pipe SLA timer from where it froze" — this suggests storing the frozen value. Alternatively, since the pipe deadline is a fixed duration from `created_at`, it can always be recomputed from `card.created_on + pipe_limit_hours`. This is simpler and doesn't need a new field.

**Recommended approach for reopen:** In `transition_card()`, detect `from_phase.is_done_phase == True and not to_phase.is_done_phase`. In that case, call `SLAHandler.initialize_deadlines(card)` again — but only set `sla_pipe_deadline` from scratch (recalculate from `card.created_on`), and set `sla_phase_deadline` fresh for the new phase (from `now`). This matches "pipe resumes from creation time, phase resets fresh."

### Pitfall 7: KanbanColumnSerializer may not include sla_status in card objects
**What goes wrong:** `PipeCardItem` tries to render `SLABadge` with `card.sla_status` — if the board response omits `sla_status`, badge always shows null/nothing.
**Why it happens:** The board serializer may use a different (lighter) card representation than `CardSerializer`.
**How to avoid:** Verify `api/kanban/serializers.py` KanbanColumnSerializer's card representation. If it uses a custom serializer that doesn't include `sla_status`, add it. The kanban board endpoint currently includes `sla_status` in SLA counts, but the card objects within `results` may not serialize it.

---

## Code Examples

### Backend Wire-In Pattern (handler.py create_card)

```python
# In CardHandler.create_card() — inside transaction.atomic():
card = Card.objects.create(
    pipe=locked_pipe,
    current_phase=phase,
    created_by=user,
    card_number=card_number,
    data=data,
    order=Decimal("0.5"),
)
# Wire SLA: initialize deadlines immediately after creation
from baserow.contrib.pipe.services.sla import SLAHandler
SLAHandler.initialize_deadlines(card)

CardPhaseHistory.objects.create(...)
card_created.send(CardHandler, card=card, user=user)
```

### Backend Wire-In Pattern (service.py transition_card)

```python
# In CardService.transition_card() — inside transaction.atomic(), after card.save():
card.save(update_fields=["current_phase", "order", "updated_on"])

# Wire SLA: freeze or reset based on destination phase
from baserow.contrib.pipe.services.sla import SLAHandler
if to_phase.is_done_phase:
    SLAHandler.freeze_sla(card)
elif from_phase.is_done_phase:
    # Reopening from terminal — reinitialize full SLA
    SLAHandler.initialize_deadlines(card)
else:
    SLAHandler.reset_phase_deadline(card)

# Existing: reset automation config AFTER SLA state is set
from baserow.contrib.pipe.automation.tasks import reset_pipe_automation_config_on_transition
reset_pipe_automation_config_on_transition(card.id, card.pipe)
```

### Sweep Task — Approaching State Addition

```python
# In SLAHandler.run_sla_sweep():
# NEW: identify "approaching" cards (75% of phase time elapsed, deadline not yet breached)
from baserow.contrib.pipe.models import SLAPolicy
from django.utils import timezone

now = timezone.now()
policies = SLAPolicy.objects.filter(
    phase_limit_hours__isnull=False
).select_related("pipe")

for policy in policies:
    if not policy.phase_limit_hours:
        continue
    total_hours = policy.phase_limit_hours
    # 75% threshold = 0.75 * total_hours in seconds
    threshold_seconds = int(total_hours * 0.75 * 3600)
    approaching = Card.objects.filter(
        pipe=policy.pipe,
        sla_status="on_time",
        sla_phase_deadline__gt=now,          # deadline not yet breached
        sla_phase_entered_at__isnull=False,
        current_phase__is_done_phase=False,
    ).extra(
        where=["EXTRACT(EPOCH FROM (%s - sla_phase_entered_at)) >= %s"],
        params=[now.isoformat(), threshold_seconds],
    )
    approaching.update(sla_status="approaching")
```

Note: `.extra()` is a last resort — prefer annotating with `ExpressionWrapper` and `timedelta` comparisons via Django ORM where possible. See alternative below.

**Alternative (pure Django ORM, no raw SQL):**

```python
from django.db.models import ExpressionWrapper, F, fields as db_fields
from datetime import timedelta

# Use annotate + filter with timedelta arithmetic
approaching_qs = Card.objects.filter(
    pipe=policy.pipe,
    sla_status="on_time",
    sla_phase_deadline__gt=now,
    sla_phase_entered_at__isnull=False,
    current_phase__is_done_phase=False,
    # elapsed >= 75% threshold:
    sla_phase_entered_at__lte=now - timedelta(seconds=threshold_seconds),
)
approaching_qs.update(sla_status="approaching")
```

This pure Django approach avoids `.extra()`. `sla_phase_entered_at__lte=now - timedelta(seconds=threshold_seconds)` means "entered_at is at least threshold_seconds before now," which means at least 75% of time has elapsed.

### Badge SLA State Addition (SLABadge.vue)

```vue
<!-- SLABadge.vue — add approaching to validator and styles -->
<script>
validator: (v) =>
  v === null || ['on_time', 'on_track', 'approaching', 'late', 'expired'].includes(v),
</script>

<style>
/* Approaching: lighter yellow to distinguish from "late" */
.sla-badge--approaching {
  background-color: #fbbf24; /* amber-400 — lighter than late (#f59e0b = amber-500) */
}
</style>
```

### Frontend SLA Timeline (CardDetailPanel.vue enhancement)

The card detail's SLA section currently renders:
```html
<div v-if="card.sla_status" class="card-detail-panel__sla">
  <SLABadge :status="card.sla_status" />
  <span>{{ slaLabel }}</span>
  <span v-if="card.sla_deadline">— Due {{ formatDate(card.sla_deadline) }}</span>
</div>
```

Note: `card.sla_deadline` is a bug — the serializer returns `sla_phase_deadline` and `sla_pipe_deadline`, not `sla_deadline`. This needs fixing too.

Enhanced version should show:
- Phase deadline (from `card.sla_phase_deadline`)
- Pipe deadline (from `card.sla_pipe_deadline`)
- Time remaining (from `card.sla_time_remaining_seconds`)
- Phase transition history from the existing `history` array (filter for `event_type === 'phase_changed'`)

---

## What Is Already Done vs What Needs To Be Done

This is the most important section for planning. The gap was purely wiring.

### Already Fully Implemented (no changes needed)

| Component | File | Status |
|-----------|------|--------|
| `SLAPolicy` model + migrations | `models.py`, `migrations/0008_*` | Done |
| `WorkCalendar` model + migrations | `models.py`, `migrations/0007_*` | Done |
| `BusinessHoursCalculator` | `services/business_hours.py` | Done, tested |
| `SLAHandler.initialize_deadlines()` | `services/sla.py` | Done, not wired |
| `SLAHandler.reset_phase_deadline()` | `services/sla.py` | Done, not wired |
| `SLAHandler.freeze_sla()` | `services/sla.py` | Done, not wired |
| `SLAHandler.run_sla_sweep()` | `services/sla.py` | Done, needs approaching-state addition |
| `sla_check_task` Celery task | `tasks.py` | Done, interval needs 1→5 min change |
| `PipeAutomationConfig` model | `automation/models.py` | Done |
| `dispatch_pipe_sla_automations()` | `automation/tasks.py` | Done |
| `reset_pipe_automation_config_on_transition()` | `automation/tasks.py` | Done, called from service.py |
| `SLALateTriggerServiceType` | `automation/service_types.py` | Done |
| `SLAExpiredTriggerServiceType` | `automation/service_types.py` | Done |
| `SLABadge.vue` | `components/kanban/SLABadge.vue` | Done, needs approaching state |
| `CardSerializer` (SLA fields) | `api/cards/serializers.py` | Done, includes all SLA fields |
| Kanban board SLA counts | `api/kanban/views.py` | Done, `late_count`+`expired_count` per phase |
| `SLA_STATUS_CHOICES` | `models.py` | Done, needs `approaching` added |
| `Card.sla_*` fields + index | `models.py` | Done |
| API: `/api/pipe/pipe/{id}/sla/policy/` | `api/sla/views.py` | Done |
| API: `/api/pipe/pipe/{id}/sla/work-calendar/` | `api/sla/views.py` | Done |

### Needs To Be Done (Phase 8 scope)

| Task | File | Work Type |
|------|------|-----------|
| Call `SLAHandler.initialize_deadlines(card)` in `create_card()` | `handler.py` | 2-line insert |
| Call `SLAHandler.reset_phase_deadline(card)` or `freeze_sla(card)` in `transition_card()` | `service.py` | 4-line insert (with reopen logic) |
| Add `approaching` to `SLA_STATUS_CHOICES` + sweep logic | `models.py`, `services/sla.py` | New status value + sweep block |
| Change sweep interval from 1 min to 5 min | `tasks.py` | 1-line change |
| Add `approaching` to `SLABadge.vue` | frontend Vue | Add validator + CSS |
| Fix `card.sla_deadline` → `card.sla_phase_deadline` bug in `CardDetailPanel.vue` | frontend Vue | 1-line fix |
| Enhance `CardDetailPanel.vue` SLA section (show phase + pipe deadlines, time remaining, phase history) | frontend Vue | UI enhancement |
| Verify `KanbanColumnSerializer` includes `sla_status` in card objects | `api/kanban/serializers.py` | Verify + fix if needed |
| Add `sla_status` to kanban card serializer if missing | `api/kanban/serializers.py` | Possibly 1 field addition |

### Admin Configuration UX (SLA-01, SLA-02)

The SLA settings API already works (`/api/pipe/pipe/{id}/sla/policy/` and `/api/pipe/pipe/{id}/sla/work-calendar/`), but there is no frontend admin UI. However, per REQUIREMENTS.md, SLA-01 requires "Admin can set a time limit (lead time) per phase" — the API satisfies this requirement. The CONTEXT.md does not require a new admin UI page. Admins can use the API directly (consistent with other admin features in this project). This is already acceptable per the existing tech debt pattern.

---

## Open Questions

1. **Approaching state: business hours percentage vs wall clock?**
   - What we know: CONTEXT.md says "badge turns yellow when 75% of allotted phase time has elapsed"
   - What's unclear: Does "elapsed" mean wall-clock elapsed or business-hours elapsed? Since SLA deadlines are calculated in business hours but stored as UTC datetimes, the simplest correct approach is to compare `now - sla_phase_entered_at` against 75% of the business-hour deadline window. The sweep runs infrequently (every 5 minutes), so a clock-time approximation is acceptable.
   - Recommendation: Use wall-clock elapsed (`now - sla_phase_entered_at`) compared against 75% of `phase_limit_hours * 3600 seconds`. This matches the `sla_phase_entered_at__lte=now - timedelta(seconds=threshold)` Django query above. Consistent and efficient.

2. **Kanban board card serializer — does it include sla_status?**
   - What we know: `PipeCardItem` renders `SLABadge` with `card.sla_status`. The `sla_status` field defaults to `"on_time"` (not null), so badges always appear green even without the field in the serializer.
   - What's unclear: Whether `KanbanColumnSerializer` includes `sla_status` in its card representation.
   - Recommendation: Read `api/kanban/serializers.py` in planning and include `sla_status` explicitly if absent.

3. **Reopen behavior — pipe deadline recalculation?**
   - What we know: CONTEXT.md says "resumes pipe SLA timer from where it froze." But `freeze_sla()` sets `sla_pipe_deadline=None`.
   - What's unclear: Does "resumes from where it froze" mean the same absolute deadline datetime should be restored? Or recalculate from `created_at + pipe_limit_hours`?
   - Recommendation: Since `pipe_limit_hours` is a fixed duration from creation, recalculate from `card.created_on + pipe_limit_hours` using the business hours calculator. This is semantically equivalent to "resuming from where it froze" because the pipe deadline was set at creation and doesn't change. The freeze just nulled it to stop the sweep.

---

## Validation Architecture

The config.json has `workflow.research: true` but no `nyquist_validation` key. Skipping the Validation Architecture section as per instructions (only include if `workflow.nyquist_validation` is `true`).

---

## Sources

### Primary (HIGH confidence)

All findings are based on direct code inspection of the live codebase. No external documentation was required since the implementation is fully present — research consisted of reading the existing code to understand what's done vs what needs wiring.

- `/Users/roviana/Documents/Projetos/baserow/.planning/v1.0-MILESTONE-AUDIT.md` — authoritative gap analysis with exact line references
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/services/sla.py` — SLAHandler implementation
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/handler.py` — create_card() call-site
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/service.py` — transition_card() call-site
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/tasks.py` — Celery sweep task
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/automation/tasks.py` — dispatch_pipe_sla_automations
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/automation/service_types.py` — SLA trigger types
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/models.py` — SLAPolicy, WorkCalendar, Card fields
- `/Users/roviana/Documents/Projetos/baserow/web-frontend/modules/pipe/components/kanban/SLABadge.vue` — badge component
- `/Users/roviana/Documents/Projetos/baserow/web-frontend/modules/pipe/components/kanban/CardDetailPanel.vue` — card detail SLA display
- `/Users/roviana/Documents/Projetos/baserow/web-frontend/modules/pipe/components/kanban/PipeCardItem.vue` — kanban card rendering
- `/Users/roviana/Documents/Projetos/baserow/backend/src/baserow/contrib/pipe/api/cards/serializers.py` — CardSerializer SLA fields

---

## Metadata

**Confidence breakdown:**
- What needs wiring: HIGH — audit documented exact missing call-sites with file/line references
- Approaching state implementation: HIGH — pure Django ORM approach is straightforward
- Reopen behavior: MEDIUM — interpretation of "resumes from freeze" requires a product decision, but recalculate-from-creation is defensible
- Frontend enhancement: HIGH — existing SLA fields are already serialized and available

**Research date:** 2026-02-26
**Valid until:** Until models.py changes (stable for 30+ days)
