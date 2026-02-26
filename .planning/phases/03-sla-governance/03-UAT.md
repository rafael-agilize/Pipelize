---
status: complete
phase: 03-sla-governance
source: [03-01-SUMMARY.md, 03-02-SUMMARY.md, 03-03-SUMMARY.md]
started: 2026-02-26T12:00:00Z
updated: 2026-02-26T12:45:00Z
---

## Current Test

[testing complete]

## Tests

### 1. WorkCalendar API — GET Default Config
expected: GET /api/pipe/pipes/{id}/work-calendar/ returns 200 with default values: timezone="America/Sao_Paulo", work_start="09:00:00", work_end="18:00:00", working_days=[0,1,2,3,4], state_subdiv="SP", custom_holidays=[]
result: pass

### 2. WorkCalendar API — PUT Custom Config
expected: PUT /api/pipe/pipes/{id}/work-calendar/ with custom timezone, hours, and working_days returns 200 with updated values persisted
result: pass

### 3. SLAPolicy API — GET Default
expected: GET /api/pipe/pipes/{id}/sla-policy/ returns 200 with nulls or 404 if no policy exists
result: pass

### 4. SLAPolicy API — PUT With Limits
expected: PUT /api/pipe/pipes/{id}/sla-policy/ with phase_limit_hours=8 and pipe_limit_hours=24 returns 200 with values saved
result: pass

### 5. Card Detail — SLA Fields Present
expected: GET card detail API includes sla_status, sla_phase_deadline, sla_pipe_deadline, sla_time_remaining_seconds, and sla_indicator_color fields in response
result: pass

### 6. SLA Indicator Colors
expected: Card SLA indicator shows green for on_time status, yellow for late status, and red for expired status
result: pass

### 7. BusinessHoursCalculator — Skips Weekends and Holidays
expected: Adding business hours to a Friday afternoon correctly skips to Monday. Brazilian holidays are also skipped in deadline calculation
result: pass

### 8. SLA Sweep — Status Transitions
expected: Running sla_check_task marks cards past phase_deadline as "late" and cards past pipe_deadline as "expired". Cards in done phases are skipped
result: pass

### 9. Card SLA Initialization on Create
expected: When a card is created in a pipe with SLAPolicy, sla_phase_deadline and sla_pipe_deadline are computed from business hours. sla_status starts as "on_time"
result: pass

### 10. Phase Transition Resets Phase Deadline
expected: When a card moves to a new phase, sla_phase_deadline is recalculated from the new entry time using phase_limit_hours. sla_pipe_deadline remains unchanged
result: pass

## Summary

total: 10
passed: 10
issues: 0
pending: 0
skipped: 0

## Gaps

[none]
