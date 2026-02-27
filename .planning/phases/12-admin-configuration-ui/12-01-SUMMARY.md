---
phase: 12-admin-configuration-ui
plan: 01
subsystem: frontend-kanban
tags: [settings-modal, work-calendar, sla-policy, start-form, ui]
dependency_graph:
  requires:
    - "web-frontend/modules/pipe/services/kanban.js (pattern reference)"
    - "backend: GET/PUT /api/pipe/pipes/{pipe_id}/work-calendar/"
    - "backend: GET/PUT /api/pipe/pipes/{pipe_id}/sla-policy/"
    - "backend: GET/PATCH /api/pipe/pipe/{pipe_id}/start-form/"
  provides:
    - "PipeSettingsModal: admin settings entry point from kanban filter bar"
    - "PipeSettingsService: 10-method API client (work-calendar, sla-policy, start-form, phase-rules)"
    - "PipeSettingsCalendarTab: work calendar UI (weekdays, times, timezone, holidays)"
    - "PipeSettingsSLATab: SLA policy UI (phase limit + pipe limit table with bh/bd conversion)"
    - "PipeSettingsStartFormTab: start form field picker with drag reorder and required toggle"
  affects:
    - "KanbanFilterBar: gear icon button"
    - "PipeKanbanBoard: showSettings state and modal rendering"
tech_stack:
  added: []
  patterns:
    - "debounce auto-save (600ms) on all settings tabs"
    - "ISO weekday indices [0-6] hardcoded (0=Mon) — never derive from JS Date.getDay()"
    - "field_options as ordered array — never convert to object (Pitfall 4)"
    - "SLA endpoints use /pipes/ plural, all others /pipe/ singular"
key_files:
  created:
    - web-frontend/modules/pipe/services/pipeSettings.js
    - web-frontend/modules/pipe/components/kanban/PipeSettingsModal.vue
    - web-frontend/modules/pipe/components/kanban/PipeSettingsCalendarTab.vue
    - web-frontend/modules/pipe/components/kanban/PipeSettingsSLATab.vue
    - web-frontend/modules/pipe/components/kanban/PipeSettingsStartFormTab.vue
  modified:
    - web-frontend/modules/pipe/locales/en.json
    - web-frontend/modules/pipe/components/kanban/KanbanFilterBar.vue
    - web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue
decisions:
  - "SLA tab uses table layout with two rows (phase limit, pipe limit) per CONTEXT.md locked decision — matches global SLAPolicy fields, not per-phase"
  - "ISO weekday indices hardcoded as [{index:0,key:'dayMon'},...] array — prevents JS getDay() off-by-one bug"
  - "field_options stays as ordered array on save — array order = form field display order"
  - "Saved indicator uses Date.now()-savedAt<2000 pattern with $forceUpdate after 2100ms timeout"
metrics:
  duration: 4 min
  completed_date: "2026-02-27T23:15:10Z"
  tasks_completed: 2
  files_created: 5
  files_modified: 3
---

# Phase 12 Plan 01: Pipe Settings Modal with Calendar, SLA, and Start Form Tabs Summary

**One-liner:** Settings modal with gear icon trigger, three auto-saving config tabs (work calendar, SLA policy two-row table, start form drag field picker).

## Tasks Completed

| # | Task | Commit | Files |
|---|------|--------|-------|
| 1 | Create pipeSettings service and add i18n keys | 5d8ab9308 | pipeSettings.js, en.json |
| 2 | Create PipeSettingsModal + 3 tabs + gear icon + board integration | bf68478f0 | PipeSettingsModal.vue, PipeSettingsCalendarTab.vue, PipeSettingsSLATab.vue, PipeSettingsStartFormTab.vue, KanbanFilterBar.vue, PipeKanbanBoard.vue |

## What Was Built

**pipeSettings.js service:** 10-method API client covering all settings endpoints. Critical URL distinction: SLA uses `/pipe/pipes/` (plural), all other endpoints use `/pipe/pipe/` (singular). Prevents 404s from wrong URL prefix (Pitfall 1 from research).

**PipeSettingsModal.vue:** Fixed overlay modal (z-index 200) with backdrop blur, slide-in animation (matching RuleFillModal pattern), Tabs/Tab core components for three tabs, ESC key and backdrop click to close, focus trap on mount.

**PipeSettingsCalendarTab.vue:** Timezone dropdown (Brazilian + common international zones), 7-row working days grid with hardcoded ISO weekday indices [0=Mon, 6=Sun] (never derived from JS Date.getDay()), per-day enable/disable checkbox with start/end time pickers, custom holidays CRUD (add with name+date input, remove button), debounced auto-save with HH:MM:SS conversion, inline saved indicator.

**PipeSettingsSLATab.vue:** Two-row table layout (phase limit row + pipe limit row) mapping to global SLAPolicy fields (`phase_limit_hours`, `pipe_limit_hours`). Unit conversion: 1 business day = 9 hours. No Limit badges displayed when value is null. Clear button to reset to null. Debounced auto-save.

**PipeSettingsStartFormTab.vue:** Two-column layout (Available Fields left, Form Fields right). Drag-and-drop between columns and reorder within right column. Required toggle per field. Form metadata (title, description, public toggle). `field_options` saved as ordered array preserving display order.

**KanbanFilterBar.vue:** Gear icon button added right of the sort dropdown, emits `open-settings`, hover animation (gear rotation 0-60deg), teal accent color.

**PipeKanbanBoard.vue:** `showSettings: false` data property, `KanbanFilterBar` wired with `@open-settings="showSettings = true"`, `PipeSettingsModal` rendered conditionally with `v-if="showSettings"`.

## Deviations from Plan

None - plan executed exactly as written.

## Self-Check: PASSED

- [x] web-frontend/modules/pipe/services/pipeSettings.js — created
- [x] web-frontend/modules/pipe/components/kanban/PipeSettingsModal.vue — created
- [x] web-frontend/modules/pipe/components/kanban/PipeSettingsCalendarTab.vue — created
- [x] web-frontend/modules/pipe/components/kanban/PipeSettingsSLATab.vue — created
- [x] web-frontend/modules/pipe/components/kanban/PipeSettingsStartFormTab.vue — created
- [x] web-frontend/modules/pipe/locales/en.json — updated
- [x] web-frontend/modules/pipe/components/kanban/KanbanFilterBar.vue — gear icon + emits
- [x] web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue — showSettings + modal render
- [x] Commit 5d8ab9308 — Task 1
- [x] Commit bf68478f0 — Task 2
