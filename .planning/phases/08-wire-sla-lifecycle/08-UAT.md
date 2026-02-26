---
status: complete
phase: 08-wire-sla-lifecycle
source: [08-01-SUMMARY.md, 08-02-SUMMARY.md]
started: 2026-02-26T23:28:00Z
updated: 2026-02-26T23:41:00Z
---

## Current Test

[testing complete]

## Tests

### 1. SLA Deadlines Initialized on Card Creation
expected: When creating a new card in a pipe with SLA policies, the card detail panel should show an SLA section with a green "On time" badge, phase deadline, and pipe deadline dates.
result: pass
notes: Card #6 created via API shows sla_status=on_time, sla_phase_deadline=2026-02-27T20:00:00Z, sla_pipe_deadline=2026-03-03T18:00:00Z. Required holidays package install and WorkCalendar creation for pipe 188. Frontend card detail confirmed all fields visible.

### 2. SLA Badge Displays on Card in Kanban Board
expected: Cards on the kanban board should display a small colored SLA badge dot. Cards with "on_time" status show a green dot.
result: pass
notes: All cards show colored dot badges on the kanban board. Green dots confirmed for on_time cards, amber for approaching, yellow-orange for late, red for expired.

### 3. Card Detail Panel Shows Phase Deadline
expected: Opening a card's detail panel should show a "Phase Deadline" row with a formatted date and time (e.g., "Feb 27, 2026, 10:30 AM").
result: pass
notes: Card #6 detail shows "Phase deadline: 27 de fev. de 2026, 17:00" — correctly formatted with localized date/time.

### 4. Card Detail Panel Shows Pipe Deadline
expected: Opening a card's detail panel should show a "Pipe Deadline" row with a formatted date and time.
result: pass
notes: Card #6 detail shows "Pipe deadline: 3 de mar. de 2026, 15:00" — correctly formatted.

### 5. Card Detail Panel Shows Time Remaining
expected: The SLA section header should show time remaining (e.g., "2d 3h remaining" or "45m remaining") next to the status label.
result: pass
notes: Card #6 detail shows "20h 21m remaining" next to the "On time" label.

### 6. SLA Badge Approaching Status (Amber Color)
expected: The SLABadge component supports an "approaching" status that renders with amber/yellow (#fbbf24) color. This appears when a card has consumed 75% of its SLA time.
result: pass
notes: Card #5 set to "approaching" status shows distinct amber dot on board and "Approaching deadline" label in detail panel. Visually distinct from green (on_time) and yellow-orange (late).

### 7. Card Detail SLA Section Layout
expected: The SLA section in card detail should show: (1) status badge + label + time remaining on first row, (2) phase deadline row below, (3) pipe deadline row below that. Layout should be vertical (flex-column).
result: pass
notes: Card #6 detail shows vertical layout: first row has green dot + "On time" + "20h 21m remaining", then "Phase deadline" row, then "Pipe deadline" row. flex-column layout confirmed.

### 8. SLA Status Labels Correct
expected: Card detail panel shows correct labels: "On time" for on_time, "Approaching deadline" for approaching, "Late" for late, "Expired" for expired.
result: pass
notes: Verified via accessibility snapshot — Card #2 "Expired", Card #3 "Late", Card #5 "Approaching deadline", Card #6 "On time". All labels correct. Card #5 detail panel also confirms "Approaching deadline" label.

## Summary

total: 8
passed: 8
issues: 0
pending: 0
skipped: 0

## Gaps

[none]
