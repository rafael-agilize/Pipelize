---
phase: 03-sla-governance
plan: "01"
subsystem: sla-engine
tags: [sla, business-hours, work-calendar, dst, holidays, tdd]
dependency_graph:
  requires: []
  provides:
    - WorkCalendar model (OneToOneField to Pipe, per-pipe SLA config)
    - BusinessHoursCalculator service (add_business_hours, elapsed_business_hours, is_working_moment)
  affects:
    - 03-02 (SLA policy model uses BusinessHoursCalculator)
    - 03-03 (SLA deadline computation via add_business_hours)
tech_stack:
  added:
    - holidays==0.83 (Brazilian public holidays; 0.91 from plan does not exist, 0.83 is latest)
  patterns:
    - TDD: RED (failing tests) -> GREEN (implementation) per-commit cycle
    - zoneinfo.ZoneInfo exclusively (pytz banned per STATE.md)
    - UTC-in, UTC-out arithmetic; local time only for day-boundary logic
key_files:
  created:
    - backend/src/baserow/contrib/pipe/models.py (WorkCalendar model added)
    - backend/src/baserow/contrib/pipe/migrations/0007_workcalendar.py
    - backend/src/baserow/contrib/pipe/services/__init__.py
    - backend/src/baserow/contrib/pipe/services/business_hours.py
    - backend/tests/baserow/contrib/pipe/test_work_calendar.py
    - backend/tests/baserow/contrib/pipe/test_business_hours_calculator.py
  modified:
    - backend/pyproject.toml (holidays==0.83 added)
decisions:
  - "holidays==0.91 does not exist; used 0.83 (latest available); API is identical"
  - "Work day window is 09:00-18:00 = 9h, not 8h; plan description had inconsistent arithmetic"
  - "Nov 2 (Finados) is a holiday in SP; DST test uses Nov 9 (non-holiday Monday)"
  - "Jan 2 2027 is Saturday; year-boundary test lands on Jan 4 2027 Mon"
  - "Migration written manually; makemigrations blocked by premium/enterprise module absence in dev env"
  - "Tests run with full PYTHONPATH including premium/enterprise backend src dirs"
  - "Pipe created via Pipe.objects.create() in tests; no create_pipe_application fixture exists yet"
metrics:
  duration: "~20 min"
  completed_date: "2026-02-26"
  tasks_completed: 2
  files_changed: 7
---

# Phase 3 Plan 01: WorkCalendar + BusinessHoursCalculator Summary

**One-liner:** DST-safe business hours engine with Brazilian holiday support using holidays 0.83 and zoneinfo.

## What Was Built

### WorkCalendar Model
A Django model (`OneToOneField` to `Pipe`) storing per-pipe business hours configuration:
- `timezone` — defaults to `"America/Sao_Paulo"`
- `work_start` / `work_end` — defaults 09:00 / 18:00
- `working_days` — defaults `[0,1,2,3,4]` (Mon-Fri) via `default_working_days()` module-level function (migration-serializable)
- `state_subdiv` — defaults `"SP"` (São Paulo state holidays)
- `custom_holidays` — JSON list of `{"date": "YYYY-MM-DD", "name": "..."}` entries

Migration `0007_workcalendar.py` written manually (standard practice for this project; `makemigrations` requires premium/enterprise modules).

### BusinessHoursCalculator Service
Located at `backend/src/baserow/contrib/pipe/services/business_hours.py`.

**Methods:**
- `add_business_hours(start_utc, hours) -> deadline_utc` — Adds N business hours to a UTC datetime, returning UTC deadline. Skips weekends, Brazilian public holidays, and custom holidays.
- `elapsed_business_hours(start_utc, end_utc) -> float` — Computes elapsed business hours between two UTC datetimes.
- `is_working_moment(dt_utc) -> bool` — True if dt_utc falls within working hours on a non-holiday working day.
- `is_working_day(d) -> bool` — True if `d` is a configured weekday and not in holiday set.

**DST safety:** Always uses `ZoneInfo("UTC")` for time arithmetic comparisons. Local time is used only for day-boundary determination, never for duration arithmetic.

**Holiday coverage:** `range(current_year, current_year + 3)` ensures year-boundary deadlines (e.g., Dec 30 → Jan 2+) have correct holiday data.

### Test Suite
- `test_work_calendar.py` — 4 tests: creation defaults, custom config, custom holidays JSON round-trip, one-to-one constraint
- `test_business_hours_calculator.py` — 16 tests: same-day, cross-day, weekend skip, holiday skip, DST boundary, year boundary, custom holiday, edge cases (0h, start outside hours, start on weekend), `is_working_moment` (4 cases), `elapsed_business_hours` (2 cases)

**Total: 20 tests, all passing.**

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] holidays==0.91 does not exist**
- **Found during:** Task 1
- **Issue:** `holidays==0.91` specified in plan does not exist. Latest available is `0.83`.
- **Fix:** Used `holidays==0.83` in pyproject.toml. API identical (`country_holidays`, `keys()`).
- **Files modified:** `backend/pyproject.toml`
- **Commit:** a8020f518

**2. [Rule 1 - Bug] Test arithmetic inconsistencies (plan description errors)**
- **Found during:** Task 2 (GREEN phase)
- **Issue 1:** Plan said "add 8h → 18:00" but work window is 09:00-18:00 (9h/day). 09:00 + 8h = 17:00.
  - Fix: All "full day" tests use 9h, not 8h.
- **Issue 2:** Nov 2 (Finados) is a SP holiday; DST boundary test started on a holiday, advancing unexpectedly.
  - Fix: DST test uses Nov 9 2026 (Monday, no holiday).
- **Issue 3:** Year boundary — plan assumed Jan 2 2027 is a Friday. It's actually Saturday.
  - Fix: Year boundary test expects Jan 4 2027 Mon 14:00 (2 + 9 + 5 = 16h total).
- **Files modified:** `backend/tests/baserow/contrib/pipe/test_business_hours_calculator.py`
- **Commit:** 00631dbab

**3. [Rule 2 - Missing functionality] No create_pipe_application fixture**
- **Found during:** Task 1 (test writing)
- **Issue:** `data_fixture.create_database()` and `create_pipe_application()` do not exist.
- **Fix:** Used `Pipe.objects.create()` directly in a `_create_pipe()` helper in the test file.
- **Files modified:** `backend/tests/baserow/contrib/pipe/test_work_calendar.py`
- **Commit:** a8020f518

## Self-Check: PASSED

- FOUND: backend/src/baserow/contrib/pipe/services/business_hours.py
- FOUND: backend/src/baserow/contrib/pipe/migrations/0007_workcalendar.py
- FOUND: backend/tests/baserow/contrib/pipe/test_work_calendar.py
- FOUND: backend/tests/baserow/contrib/pipe/test_business_hours_calculator.py
- FOUND: .planning/phases/03-sla-governance/03-01-SUMMARY.md
- FOUND: commit a8020f518 (test WorkCalendar model)
- FOUND: commit 2ee89f277 (failing tests RED)
- FOUND: commit 00631dbab (implementation GREEN)
- All 20 tests pass (4 model + 16 calculator)
