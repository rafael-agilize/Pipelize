---
phase: 08-wire-sla-lifecycle
verified: 2026-02-26T22:10:24Z
status: passed
score: 13/13 must-haves verified
re_verification: false
---

# Phase 08: Wire SLA Lifecycle Verification Report

**Phase Goal:** Connect SLA deadline initialization, reset, and freeze to card creation and transition code paths (Gap Closure)
**Verified:** 2026-02-26T22:10:24Z
**Status:** PASSED
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| #  | Truth                                                                                  | Status     | Evidence                                                                          |
|----|----------------------------------------------------------------------------------------|------------|-----------------------------------------------------------------------------------|
| 1  | Creating a card initializes SLA phase and pipe deadlines based on SLAPolicy            | VERIFIED   | `handler.py:298-299` — `SLAHandler.initialize_deadlines(card)` inside `transaction.atomic()` after `Card.objects.create()` |
| 2  | Moving a card to a non-terminal phase resets the phase deadline                        | VERIFIED   | `service.py:97-98` — `SLAHandler.reset_phase_deadline(card)` in `else` branch of transition logic |
| 3  | Moving a card to a done phase freezes all SLA timers                                   | VERIFIED   | `service.py:92-93` — `SLAHandler.freeze_sla(card)` when `to_phase.is_done_phase` is True |
| 4  | Moving a card out of a done phase reinitializes the pipe deadline and sets a fresh phase deadline | VERIFIED | `service.py:94-96` — `SLAHandler.initialize_deadlines(card)` when `from_phase.is_done_phase` and not `to_phase.is_done_phase` |
| 5  | The SLA sweep identifies approaching (75% elapsed) cards and marks them accordingly    | VERIFIED   | `services/sla.py:157-173` — per-policy loop with `threshold_seconds = int(policy.phase_limit_hours * 0.75 * 3600)`, bulk updates `sla_status="approaching"` |
| 6  | The SLA sweep correctly transitions on_time -> approaching -> late -> expired          | VERIFIED   | `sla.py:181,213,223,254` — expired query uses `["on_time","approaching","late"]`; late query uses `["on_time","approaching"]`; `reset_phase_deadline` resets both `"late"` and `"approaching"` |
| 7  | AUTO-03 and AUTO-04 fire on SLA breaches detected by the sweep                         | VERIFIED   | `sla.py:189,193,231,235` — `dispatch_pipe_sla_automations` called for expired and late cards; function defined in `automation/tasks.py:10` |
| 8  | SLABadge renders a distinct amber color for approaching status                         | VERIFIED   | `SLABadge.vue:19` — validator includes `'approaching'`; `vue:27` — label "Approaching deadline"; `vue:52-53` — `.sla-badge--approaching { background-color: #fbbf24; }` |
| 9  | Card detail panel shows phase deadline with formatted date                             | VERIFIED   | `CardDetailPanel.vue:54,56` — `v-if="card.sla_phase_deadline"` with `formatDateTime(card.sla_phase_deadline)` |
| 10 | Card detail panel shows pipe deadline with formatted date                              | VERIFIED   | `CardDetailPanel.vue:60,62` — `v-if="card.sla_pipe_deadline"` with `formatDateTime(card.sla_pipe_deadline)` |
| 11 | Card detail panel shows time remaining in human-readable format                        | VERIFIED   | `CardDetailPanel.vue:254-268` — `timeRemaining` computed converts `card.sla_time_remaining_seconds` to "Xd Yh remaining" / "Xh Ym remaining" / "Overdue" |
| 12 | Card detail panel shows SLA timeline from phase transition history                     | VERIFIED   | `CardDetailPanel.vue:66-78,269` — `phaseTransitions` computed filters `history` for `event_type === 'phase_changed'`; rendered as timeline |
| 13 | SLA indicators are visible on both kanban board cards and card detail view             | VERIFIED   | `SLABadge.vue` used in `PipeCardItem` (kanban) and `CardDetailPanel.vue:47` (detail); `sla_status` field exposed by `CardSerializer` |

**Score:** 13/13 truths verified

---

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/src/baserow/contrib/pipe/handler.py` | `SLAHandler.initialize_deadlines` call in `create_card()` | VERIFIED | Line 298-299: local import + call inside `transaction.atomic()`, after `Card.objects.create()`, before `CardPhaseHistory` |
| `backend/src/baserow/contrib/pipe/service.py` | `SLAHandler.freeze_sla` / `reset_phase_deadline` / `initialize_deadlines` in `transition_card()` | VERIFIED | Lines 91-98: all three call-sites wired, BEFORE `reset_pipe_automation_config_on_transition` |
| `backend/src/baserow/contrib/pipe/services/sla.py` | Approaching state detection in `run_sla_sweep()` | VERIFIED | Lines 157-173: per-policy loop with 75% threshold; `dispatch_pipe_sla_automations` called at lines 189,193,231,235 |
| `backend/src/baserow/contrib/pipe/models.py` | `approaching` added to `SLA_STATUS_CHOICES` with `max_length=11` | VERIFIED | Lines 49-55: full 4-choice list; line 86: `max_length=11` |
| `backend/src/baserow/contrib/pipe/tasks.py` | `SLA_CHECK_MINUTES = 5` | VERIFIED | Line 13: `SLA_CHECK_MINUTES = 5` |
| `backend/src/baserow/contrib/pipe/migrations/0016_card_approaching_status.py` | Migration altering `sla_status` field | VERIFIED | File exists; correct `dependencies`, `AlterField` with all 4 choices and `max_length=11` |
| `web-frontend/modules/pipe/components/kanban/SLABadge.vue` | Approaching status variant with amber color | VERIFIED | Validator, label, and `.sla-badge--approaching { background-color: #fbbf24; }` all present |
| `web-frontend/modules/pipe/components/kanban/CardDetailPanel.vue` | Enhanced SLA section with deadlines, time remaining, and timeline | VERIFIED | `sla_phase_deadline`, `sla_pipe_deadline`, `timeRemaining`, `phaseTransitions`, `formatDateTime` all implemented |
| `web-frontend/modules/pipe/locales/en.json` | `phaseDeadline` and `pipeDeadline` keys under `detail` | VERIFIED | Lines 41-42 in `en.json` |

---

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `handler.py` | `services/sla.py` | `SLAHandler.initialize_deadlines(card)` inside `create_card()` transaction | WIRED | Local import at line 298; call at line 299; inside `transaction.atomic()` block starting line 280 |
| `service.py` | `services/sla.py` | `SLAHandler.freeze_sla / reset_phase_deadline / initialize_deadlines` in `transition_card()` | WIRED | Local import at line 91; three call-sites lines 93,96,98; placed BEFORE `reset_pipe_automation_config_on_transition` at line 107 |
| `services/sla.py` | `automation/tasks.py` | `dispatch_pipe_sla_automations` called for late and expired cards | WIRED | Local import inside `run_sla_sweep()`; called at lines 189,193 (expired), 231,235 (late); function defined at `automation/tasks.py:10` |
| `SLABadge.vue` | `backend card.sla_status` | Prop binding from `PipeCardItem` and `CardDetailPanel` | WIRED | SLABadge `validator` includes `approaching`; `CardDetailPanel.vue:47` binds `:status="card.sla_status"` |
| `CardDetailPanel.vue` | `backend CardSerializer SLA fields` | `card.sla_phase_deadline`, `card.sla_pipe_deadline` from card detail API | WIRED | `CardSerializer` exposes `sla_phase_deadline`, `sla_pipe_deadline`, `sla_time_remaining_seconds` (lines 41-58 of serializer); all consumed in template |

---

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| SLA-01 | 08-01 | Admin can set a time limit (lead time) per phase | SATISFIED | `SLAPolicy.phase_limit_hours` consumed by `initialize_deadlines` and approaching sweep |
| SLA-02 | 08-01 | Admin can set an end-to-end time limit per pipe | SATISFIED | `SLAPolicy.pipe_limit_hours` consumed by `initialize_deadlines` and expired sweep |
| SLA-03 | 08-01 | System marks cards as "late" when phase lead time is exceeded | SATISFIED | `run_sla_sweep()` transitions `on_time/approaching` to `late` when `sla_phase_deadline <= now` |
| SLA-04 | 08-01 | System marks cards as "expired" when pipe-level time limit is exceeded | SATISFIED | `run_sla_sweep()` transitions to `expired` when `sla_pipe_deadline <= now` |
| SLA-06 | 08-01 | SLA calculations respect business hours only | SATISFIED | `SLAHandler.initialize_deadlines` calls `BusinessHoursCalculator` (from Phase 03); lifecycle hooks pass `card` which carries pipe config |
| SLA-07 | 08-02 | Cards display visual SLA indicators (yellow for late, red for expired) | SATISFIED | `SLABadge.vue` renders green/amber/yellow/red per status; visible in kanban via `PipeCardItem` |
| SLA-08 | 08-02 | SLA status visible in both card detail and kanban board views | SATISFIED | `SLABadge` wired in both `PipeCardItem` (kanban) and `CardDetailPanel` (detail) |
| AUTO-03 | 08-01 | "Card late" trigger fires when phase SLA is breached | SATISFIED | `dispatch_pipe_sla_automations(card, ..., sla_status="late", ...)` called in sweep |
| AUTO-04 | 08-01 | "Card expired" trigger fires when pipe SLA is breached | SATISFIED | `dispatch_pipe_sla_automations(card, ..., sla_status="expired", ...)` called in sweep |

No orphaned requirements — all 9 IDs declared in plan frontmatter are accounted for and all 9 are mapped to Phase 8 in REQUIREMENTS.md.

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `backend/src/baserow/contrib/pipe/api/cards/serializers.py` | 7-10 | `_SLA_INDICATOR_COLORS` dict missing `"approaching"` key — returns `"green"` fallback | Info | Only affects the `sla_indicator_color` API field; no frontend component currently consumes this field (confirmed by grep). SLABadge reads `sla_status` directly. No functional breakage. |

No blocker or warning anti-patterns found. The `sla_indicator_color` gap is informational — it is an API field (from Phase 03) that predates this phase and no frontend code uses it.

---

### Human Verification Required

#### 1. End-to-End SLA Lifecycle on Card Creation

**Test:** Create a card in a pipe that has an SLAPolicy configured. Check the card's detail view immediately after creation.
**Expected:** `sla_phase_deadline` and `sla_pipe_deadline` are populated (not null), `sla_status` is `"on_time"`.
**Why human:** Requires a running dev environment with a configured SLAPolicy to confirm `initialize_deadlines` actually computes and persists non-null values.

#### 2. SLA Freeze on Move to Done Phase

**Test:** Move a card to a done phase. Check `sla_phase_deadline` and `sla_pipe_deadline` in the card detail API response.
**Expected:** Both deadline fields return `null` (frozen). SLA badge disappears or shows a neutral state.
**Why human:** Requires live drag-drop in the kanban UI and an API inspection to confirm freeze.

#### 3. Approaching Badge Color in UI

**Test:** Trigger or manually set `sla_status = "approaching"` on a card. View it on the kanban board.
**Expected:** The SLA badge renders with amber (#fbbf24) color — visually distinct from green (on_time), yellow-orange (late), and red (expired).
**Why human:** CSS rendering and visual distinctness cannot be verified programmatically.

#### 4. Card Detail SLA Panel Layout

**Test:** Open a card that has `sla_phase_deadline`, `sla_pipe_deadline`, and phase transition history. View the CardDetailPanel.
**Expected:** Three distinct rows appear: status badge + time remaining, phase deadline, pipe deadline. Timeline shows phase transitions with formatted timestamps.
**Why human:** Visual layout correctness and formatted datetime readability require human inspection.

---

### Gaps Summary

No gaps found. All 13 observable truths verified. All 9 requirement IDs fully covered. Both plans (backend lifecycle wiring + frontend SLA display) executed exactly as specified with no deviations.

The one informational note — `approaching` missing from `_SLA_INDICATOR_COLORS` — does not block any truth or requirement because the frontend does not use `sla_indicator_color`. It may be addressed as a future cleanup.

---

## Commit Verification

All four documented commits were confirmed to exist in git history:

| Commit | Description |
|--------|-------------|
| `7f135757d` | feat(08-01): wire SLA lifecycle into create_card and transition_card |
| `d06eedf5f` | feat(08-01): add approaching SLA status and update sweep interval to 5 minutes |
| `58d5ab30d` | feat(08-02): add approaching status to SLABadge |
| `632a30242` | feat(08-02): enhance CardDetailPanel with full SLA context |

---

_Verified: 2026-02-26T22:10:24Z_
_Verifier: Claude (gsd-verifier)_
