---
phase: 03-sla-governance
verified: 2026-02-26T05:00:00Z
status: gaps_found
score: 9/13 must-haves verified
re_verification: false
gaps:
  - truth: "SLAHandler initializes deadlines when a card is created (using BusinessHoursCalculator)"
    status: failed
    reason: "SLAHandler.initialize_deadlines() is defined but never called from CardHandler.create_card() or any signal receiver. The method is unit-tested with mocks but is orphaned from the actual card creation path."
    artifacts:
      - path: "backend/src/baserow/contrib/pipe/handler.py"
        issue: "create_card() does not call SLAHandler.initialize_deadlines(card) after card creation"
      - path: "backend/src/baserow/contrib/pipe/services/sla.py"
        issue: "initialize_deadlines() exists and is correctly implemented but is never invoked"
    missing:
      - "Call SLAHandler.initialize_deadlines(card) inside CardHandler.create_card() after Card.objects.create()"
  - truth: "SLAHandler resets phase deadline when a card transitions to a new phase"
    status: failed
    reason: "SLAHandler.reset_phase_deadline() is defined but never called from CardService.transition_card() or any signal receiver. Phase transitions do not reset SLA phase timers at runtime."
    artifacts:
      - path: "backend/src/baserow/contrib/pipe/service.py"
        issue: "transition_card() does not call SLAHandler.reset_phase_deadline(card) after updating current_phase"
      - path: "backend/src/baserow/contrib/pipe/services/sla.py"
        issue: "reset_phase_deadline() exists and is correctly implemented but is never invoked"
    missing:
      - "Call SLAHandler.reset_phase_deadline(card) inside CardService.transition_card() after saving the new phase"
  - truth: "SLA tracking freezes when card reaches done/terminal phase (sla_phase_deadline set to NULL)"
    status: failed
    reason: "SLAHandler.freeze_sla() is defined but never called from CardService.transition_card() or any signal receiver. Cards entering terminal phases do not have their SLA tracking frozen at runtime."
    artifacts:
      - path: "backend/src/baserow/contrib/pipe/service.py"
        issue: "transition_card() does not call SLAHandler.freeze_sla(card) when to_phase.is_done_phase is True"
      - path: "backend/src/baserow/contrib/pipe/services/sla.py"
        issue: "freeze_sla() exists and is correctly implemented but is never invoked"
    missing:
      - "In CardService.transition_card(), after saving the card to the new phase, check if to_phase.is_done_phase and call SLAHandler.freeze_sla(card) if true, otherwise call SLAHandler.reset_phase_deadline(card)"
  - truth: "SLA status appears in card detail only — NOT in board/kanban view (per CONTEXT)"
    status: partial
    reason: "CONTEXT.md explicitly states 'SLA status indicators appear in card detail only'. The plan's must_have truth also states 'NOT in board/kanban view'. However the implementation uses the same CardSerializer for both the card list endpoint (GET /pipe/{id}/phases/{id}/cards/) and card detail endpoint (GET /pipe/cards/{id}/), so SLA fields appear in both. The test test_sla_status_not_in_list_endpoint actually asserts that SLA IS present in list. Note: SLA-08 requirement says 'visible in both card detail and kanban board views' which contradicts the CONTEXT decision. This is a specification conflict, not purely an implementation gap. The current behavior satisfies SLA-08 but violates the CONTEXT.md design decision."
    artifacts:
      - path: "backend/src/baserow/contrib/pipe/api/cards/views.py"
        issue: "CardListView uses CardSerializer (same as detail) so SLA fields appear in the list/board response"
      - path: "backend/src/baserow/contrib/pipe/api/cards/serializers.py"
        issue: "No separate lightweight CardListSerializer to exclude SLA fields from list view"
    missing:
      - "Decision needed: either align SLA-08 requirement with CONTEXT.md (card detail only), or accept current behavior as intentional per SLA-08. If card detail only is desired, create a CardListSerializer without SLA fields and use it in CardListView."
---

# Phase 3: SLA Governance Verification Report

**Phase Goal:** The system automatically tracks whether cards are within their time limits and marks them late or expired — using business-hours-only calculation that correctly handles weekends, Brazilian public holidays, and DST transitions

**Verified:** 2026-02-26T05:00:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | WorkCalendar model stores business hours config, working days, timezone, state subdiv, and custom holidays per pipe | VERIFIED | `models.py` line 184: `class WorkCalendar` with OneToOneField, timezone, work_start, work_end, working_days, state_subdiv, custom_holidays |
| 2 | BusinessHoursCalculator correctly adds N business hours to a UTC start time, returning a UTC deadline | VERIFIED | `services/business_hours.py`: `add_business_hours(start_utc, hours) -> datetime` with full DST-safe implementation |
| 3 | Business hours calculation skips weekends, Brazilian public holidays, and custom holidays | VERIFIED | `is_working_day()` checks weekday membership and holiday set; `_build_holiday_set()` uses `holidays.country_holidays("BR", subdiv=...)` |
| 4 | DST transitions do not produce off-by-one hour errors | VERIFIED | All comparisons use `ZoneInfo("UTC")` for arithmetic; local time only for day-boundary logic |
| 5 | Year boundary deadlines correctly skip New Year's Day | VERIFIED | Holiday set covers `range(current_year, current_year + 3)` |
| 6 | Admin can set a per-phase time limit in business hours on SLAPolicy | VERIFIED | `SLAPolicy.phase_limit_hours = PositiveIntegerField(null=True, blank=True)` |
| 7 | Admin can set an end-to-end pipe time limit on SLAPolicy | VERIFIED | `SLAPolicy.pipe_limit_hours = PositiveIntegerField(null=True, blank=True)` |
| 8 | Both limits are optional | VERIFIED | Both fields are `null=True, blank=True` |
| 9 | Card model has sla_status, sla_phase_deadline, sla_pipe_deadline, sla_phase_entered_at fields | VERIFIED | `models.py` lines 79-99: all four SLA fields on Card model |
| 10 | SLAHandler initializes deadlines when a card is created | FAILED | `SLAHandler.initialize_deadlines()` exists but is never called from `CardHandler.create_card()` |
| 11 | SLAHandler resets phase deadline when a card transitions to a new phase | FAILED | `SLAHandler.reset_phase_deadline()` exists but is never called from `CardService.transition_card()` |
| 12 | SLA tracking freezes when card reaches done/terminal phase | FAILED | `SLAHandler.freeze_sla()` exists but is never called from `CardService.transition_card()` |
| 13 | SLA status appears in card detail only — NOT in board/kanban view (per CONTEXT) | PARTIAL | Same `CardSerializer` used in both list and detail views; CONTEXT.md says card detail only but SLA-08 requirement says both; specification conflict |

**Score:** 9/13 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/src/baserow/contrib/pipe/models.py` | WorkCalendar + SLAPolicy + Card SLA fields | VERIFIED | All three present and substantive |
| `backend/src/baserow/contrib/pipe/services/business_hours.py` | BusinessHoursCalculator with 3 methods | VERIFIED | 176 lines, fully implemented |
| `backend/src/baserow/contrib/pipe/services/sla.py` | SLAHandler with 4 lifecycle methods | VERIFIED | 174 lines, all 4 methods implemented |
| `backend/src/baserow/contrib/pipe/tasks.py` | sla_check_task Celery Singleton | VERIFIED | 43 lines, properly configured |
| `backend/src/baserow/contrib/pipe/api/sla/serializers.py` | WorkCalendarSerializer, SLAPolicySerializer, CardSLAStatusSerializer | VERIFIED | All three serializers present |
| `backend/src/baserow/contrib/pipe/api/sla/views.py` | WorkCalendarView, SLAPolicyView | VERIFIED | Both views with GET/PUT |
| `backend/src/baserow/contrib/pipe/api/sla/urls.py` | URL config for SLA endpoints | VERIFIED | 2 URL patterns registered |
| `backend/src/baserow/contrib/pipe/migrations/0007_workcalendar.py` | WorkCalendar migration | VERIFIED | Creates pipe_workcalendar table |
| `backend/src/baserow/contrib/pipe/migrations/0008_slapolicy_card_sla_fields.py` | SLAPolicy + Card SLA fields migration | VERIFIED | Creates SLAPolicy table, adds 4 Card SLA columns |
| `backend/tests/baserow/contrib/pipe/test_business_hours_calculator.py` | 8+ DST tests, min 150 lines | VERIFIED | 346 lines, 16 tests |
| `backend/tests/baserow/contrib/pipe/test_work_calendar.py` | WorkCalendar CRUD tests, min 40 lines | VERIFIED | 83 lines, 4 tests |
| `backend/tests/baserow/contrib/pipe/test_sla_models.py` | SLAPolicy model tests, min 40 lines | VERIFIED | 113 lines, 6 tests |
| `backend/tests/baserow/contrib/pipe/test_sla_handler.py` | SLAHandler tests, min 120 lines | VERIFIED | 423 lines, 13 tests |
| `backend/tests/baserow/contrib/pipe/test_sla_check_task.py` | Celery task tests, min 60 lines | VERIFIED | 212 lines, 8 tests |
| `backend/tests/baserow/contrib/pipe/test_sla_api.py` | SLA API tests, min 80 lines | VERIFIED | 371 lines, 16 tests |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `services/business_hours.py` | `models.py` | `BusinessHoursCalculator.__init__(work_calendar)` reads WorkCalendar fields | WIRED | `self.tz = ZoneInfo(work_calendar.timezone)`, `self.start_hour = work_calendar.work_start`, etc. |
| `services/business_hours.py` | `holidays` library | `holidays.country_holidays("BR", subdiv=..., years=...)` | WIRED | Line 37: `holidays.country_holidays("BR", subdiv=cal.state_subdiv or None, years=years)` |
| `services/sla.py` | `services/business_hours.py` | `SLAHandler uses BusinessHoursCalculator` | WIRED | `from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator` at line 20 |
| `services/sla.py` | `models.py` | `SLAHandler reads SLAPolicy and updates Card.sla_* fields` | WIRED | `_get_policy(pipe)`, `_get_calculator(pipe)`, `card.save(update_fields=[...])` |
| `tasks.py` | `services/sla.py` | `sla_check_task calls SLAHandler.run_sla_sweep()` | WIRED | Line 32-34: import and call inside `sla_check_task()` |
| `settings/base.py` | `tasks.py` | `CELERY_TASK_ROUTES registers pipe_sla queue` | WIRED | Line 183: `"baserow.contrib.pipe.tasks.sla_check_task": {"queue": "pipe_sla"}` |
| `api/sla/views.py` | `tasks.py` | `SLAPolicy save triggers sla_check_task.delay()` | WIRED | Module-level import at line 18; `sla_check_task.delay()` called in `SLAPolicyView.put()` |
| `api/urls.py` | `api/sla/urls.py` | `SLA URLs included in pipe API` | WIRED | `path("", include("baserow.contrib.pipe.api.sla.urls"))` |
| `api/cards/serializers.py` | Card SLA fields | `CardSerializer includes SLA fields` | WIRED | Lines 40-44: `sla_status`, `sla_phase_deadline`, `sla_pipe_deadline`, `sla_time_remaining_seconds`, `sla_indicator_color` |
| `handler.py` `create_card()` | `services/sla.py` | `SLAHandler.initialize_deadlines(card) called on card creation` | NOT_WIRED | `create_card()` has no reference to SLAHandler; SLA deadlines never set at runtime on card creation |
| `service.py` `transition_card()` | `services/sla.py` | `SLAHandler.reset_phase_deadline(card) called on phase transition` | NOT_WIRED | `transition_card()` has no reference to SLAHandler; phase SLA timer never reset at runtime |
| `service.py` `transition_card()` | `services/sla.py` | `SLAHandler.freeze_sla(card) called when entering terminal phase` | NOT_WIRED | `transition_card()` does not check `is_done_phase` or call `freeze_sla()` |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| SLA-01 | 03-02 | Admin can set a time limit per phase | SATISFIED | `SLAPolicy.phase_limit_hours` field exists; GET/PUT `/api/pipe/pipes/{id}/sla-policy/` endpoint works |
| SLA-02 | 03-02 | Admin can set an end-to-end time limit per pipe | SATISFIED | `SLAPolicy.pipe_limit_hours` field exists; same endpoint |
| SLA-03 | 03-02, 03-03 | System marks cards as "late" when phase lead time exceeded | PARTIAL | `run_sla_sweep()` correctly marks late in bulk; BUT `initialize_deadlines()` is never called so `sla_phase_deadline` is always NULL on real cards — bulk sweep cannot mark any card late |
| SLA-04 | 03-02, 03-03 | System marks cards as "expired" when pipe-level time exceeded | PARTIAL | `run_sla_sweep()` correctly marks expired in bulk; BUT `initialize_deadlines()` is never called so `sla_pipe_deadline` is always NULL on real cards — bulk sweep cannot mark any card expired |
| SLA-05 | 03-01 | Admin can configure a Work Calendar | SATISFIED | WorkCalendar model + GET/PUT endpoint; 7 configurable fields |
| SLA-06 | 03-01 | SLA calculations respect business hours only | SATISFIED | BusinessHoursCalculator correctly excludes non-working time; 16 tests passing |
| SLA-07 | 03-03 | Cards display visual SLA indicators | SATISFIED | `sla_indicator_color` (green/yellow/red) in CardSerializer; `sla_time_remaining_seconds` computed field |
| SLA-08 | 03-03 | SLA status visible in card detail and kanban board views | SPECIFICATION CONFLICT | SLA-08 says "both card detail and kanban board views"; CONTEXT.md says "card detail only". Current implementation exposes SLA in both views (via shared CardSerializer). Requirement text is satisfied but design decision is violated. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `handler.py` | 267-284 | `create_card()` creates card but never calls `SLAHandler.initialize_deadlines(card)` | BLOCKER | Deadlines are never set at card creation; `sla_phase_deadline` and `sla_pipe_deadline` remain NULL; `run_sla_sweep()` can never mark any real card as late or expired |
| `service.py` | 33-61 | `transition_card()` changes phase but never calls `SLAHandler.reset_phase_deadline(card)` or `freeze_sla(card)` | BLOCKER | Phase SLA timer never resets on transitions; terminal phase cards are never frozen |

No TODO/FIXME/placeholder comments found in SLA implementation files. No empty return statements in core logic.

### Human Verification Required

None needed — all critical verification items can be assessed programmatically.

### Gaps Summary

The SLA governance system has a **critical wiring gap**: the `SLAHandler` lifecycle methods (`initialize_deadlines`, `reset_phase_deadline`, `freeze_sla`) are fully implemented and pass unit tests with mocks, but are **never connected to the actual card creation and phase transition code paths**.

This means:
- When a card is created, `sla_phase_deadline` and `sla_pipe_deadline` remain NULL (the Card model defaults to `null=True`)
- When a card moves between phases, the phase SLA timer is never reset
- When a card enters a terminal phase, SLA tracking is never frozen
- Consequently, `run_sla_sweep()` — despite being correctly implemented — can never mark any real card as "late" or "expired" because the deadlines it compares against are all NULL

**Three specific fixes are needed:**

1. In `backend/src/baserow/contrib/pipe/handler.py`, inside `CardHandler.create_card()`, after `card_created.send(...)`:
   ```python
   SLAHandler.initialize_deadlines(card)
   ```

2. In `backend/src/baserow/contrib/pipe/service.py`, inside `CardService.transition_card()`, after saving the card:
   ```python
   if to_phase.is_done_phase:
       SLAHandler.freeze_sla(card)
   else:
       SLAHandler.reset_phase_deadline(card)
   ```

3. Import `SLAHandler` at the appropriate location in both files.

**Secondary finding**: SLA-08 requirement ("SLA status is visible in both card detail and kanban board views") conflicts with the CONTEXT.md design decision ("SLA status indicators appear in card detail only"). The current implementation satisfies the requirement text (SLA fields appear in both) but the plan's own must_have truth asserted "card detail only." This is a specification conflict requiring a product decision.

---

_Verified: 2026-02-26T05:00:00Z_
_Verifier: Claude (gsd-verifier)_
