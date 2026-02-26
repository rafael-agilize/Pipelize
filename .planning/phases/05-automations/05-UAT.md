---
status: complete
phase: 05-automations
source: 05-01-SUMMARY.md, 05-02-SUMMARY.md, 05-03-SUMMARY.md
started: 2026-02-26T15:47:00Z
updated: 2026-02-26T16:05:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Frontend Health — Login and Dashboard Load
expected: Navigating to http://localhost:3900 redirects to /login. After login, dashboard loads with sidebar showing pipe applications with fork icon.
result: issue
reported: "ECONNREFUSED 172.19.0.6:9000 — SSR failed because PRIVATE_BACKEND_URL in .env was set to http://backend:9000 (host port) instead of http://backend:8000 (container internal port). Also OOM kills from Docker memory exhaustion (7.1GB/7.65GB)."
severity: blocker

### 2. Frontend Health — After Fix
expected: After fixing PRIVATE_BACKEND_URL to http://backend:8000 and stopping non-essential containers, login page renders, login works, dashboard loads with all pipe apps visible.
result: pass

### 3. Invalid Pipe URL Handling
expected: Navigating to /pipe/99999 shows a proper 404 error page with "Back to dashboard" button.
result: pass

### 4. Pipe Creation — Empty Name Validation
expected: Submitting empty pipe name shows "This field is required." validation error.
result: pass

### 5. Pipe Creation — XSS Resistance
expected: Creating a pipe with name `<script>alert("xss")</script>` should NOT execute JavaScript. Name should be displayed as escaped text.
result: pass

### 6. Rapid Pipe Switching — No Console Errors
expected: Rapidly clicking through 5 different pipes in sidebar produces zero console errors.
result: pass

### 7. Pipe Creation — Valid Name
expected: Creating a pipe via Add new > Pipe works and pipe appears in sidebar.
result: pass

### 8. Automation Creation
expected: Creating an automation via Add new > Automation works and automation appears in Automations section of sidebar.
result: pass

### 9. Automation Trigger Types Registered
expected: Backend has 4 new trigger service types: pipe_card_enters_phase, pipe_card_leaves_phase, sla_card_late, sla_card_expired.
result: pass

### 10. Automation Node Types Registered
expected: Backend has 4 new node types: pipe_card_enters_phase, pipe_card_leaves_phase, sla_card_late, sla_card_expired.
result: pass

### 11. Pipe Card Data Provider Registered
expected: pipe_card data provider registered in automation_data_provider_type_registry.
result: pass

### 12. Signal Receivers Connected
expected: card_phase_changed signal has 3 receivers (2 phase-transition triggers + 1 existing).
result: pass

### 13. Recursion Depth Cap Functional
expected: _handle_signal accepts dispatch_depth parameter from signal kwargs (not hardcoded).
result: pass

### 14. SLA Dispatch and Reset Functions
expected: dispatch_pipe_sla_automations and reset_pipe_automation_config_on_transition importable from tasks module.
result: pass

### 15. PipeAutomationConfig Model
expected: PipeAutomationConfig has fields: card_id, pipe, late_fired, expired_fired with unique_together constraint.
result: pass

## Summary

total: 15
passed: 14
issues: 1
pending: 0
skipped: 0

## Gaps

- truth: "Frontend loads without errors on first visit"
  status: fixed
  reason: "PRIVATE_BACKEND_URL in .env was http://backend:9000 (host-mapped port) instead of http://backend:8000 (internal container port). SSR settings.load() could not reach backend. Also Docker memory exhaustion caused OOM kills."
  severity: blocker
  test: 1
  root_cause: ".env misconfiguration — PRIVATE_BACKEND_URL used host port 9000 instead of internal port 8000"
  artifacts:
    - path: ".env"
      issue: "PRIVATE_BACKEND_URL=http://backend:9000 should be http://backend:8000"
  missing:
    - "Fix applied: changed PRIVATE_BACKEND_URL to http://backend:8000 in .env"
    - "Stopped non-essential containers (storybook, flower, otel-collector, celery-export-worker) to free ~2.8GB Docker memory"
  debug_session: "Playwright + docker logs investigation"
