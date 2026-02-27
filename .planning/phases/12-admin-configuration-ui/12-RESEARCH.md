# Phase 12: Admin Configuration UI - Research

**Researched:** 2026-02-27
**Domain:** Vue 3 / Nuxt 3 frontend UI — settings modal, tab navigation, drag-and-drop, auto-save forms
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Settings panel structure**
- Settings modal accessed from a gear icon on the kanban board header
- Fixed tabs always visible: Calendar, SLA, Start Form
- Auto-save on change with inline feedback (toast or checkmark)
- Phase Rules are NOT in the pipe settings modal — they live in the phase column menu

**Work Calendar editing**
- Each working day shows a row with a toggle checkbox + start/end time pickers (e.g., 08:00–18:00)
- Unchecked days are grayed out with no time pickers shown
- Holidays managed as a simple list: name + date picker, add/remove buttons, no recurring logic
- No summary/preview of effective working hours — keep it simple

**SLA Policy configuration**
- Table layout listing each phase with columns for "Phase time limit" and "Total pipe time limit"
- Numeric input + unit dropdown with business hours (bh) and business days (bd) as options
- Phases without SLA limits show a subtle "No limit set" badge to highlight coverage gaps
- Clearing an SLA field auto-saves without confirmation — consistent with auto-save pattern

**Start Form configuration**
- Drag-and-drop field list: available fields on left, selected/ordered fields on right
- Toggle "required" per selected field
- No live preview in settings — admin uses the share link to see the actual form

**Phase Rule management**
- Accessed from the phase column kebab menu → "Manage Rules"
- Opens a focused modal for that specific phase's rules
- Rules displayed as ordered summary cards: condition summary, action, order number
- Drag to reorder rules
- Click card to expand inline for editing (condition builder + action picker)
- "Add rule" creates a new expanded card at the bottom
- No nested modals — inline expansion only

### Claude's Discretion
- Exact layout spacing and typography within the settings modal
- Loading states and error handling
- Empty state illustrations/messages for unconfigured tabs
- Condition builder UI details for phase rules

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| SLA-05 | Admin can configure a Work Calendar (business hours, weekends, holidays) from the frontend UI | WorkCalendarView (PUT `/api/pipe/pipes/{pipe_id}/work-calendar/`) is ready. WorkCalendarSerializer exposes all fields needed: timezone, work_start, work_end, working_days, state_subdiv, custom_holidays |
| FORM-01 | Admin can configure a Start Form for a pipe with selected initial fields from the frontend UI | StartFormConfigView (PATCH `/api/pipe/pipe/{pipe_id}/start-form/`) is ready. StartFormUpdateSerializer handles title, description, field_options (array order = form field order), public toggle |
</phase_requirements>

---

## Summary

All backend models, APIs, and serializers for this phase are fully implemented in prior phases (3, 6, 4). Phase 12 is entirely a frontend task — no backend changes are needed. The work splits cleanly into two plans: Plan 12-01 builds the Pipe Settings modal with Calendar and SLA tabs (gear icon in KanbanFilterBar), and Plan 12-02 adds the Start Form configuration tab and the Phase Rule management modal (accessed from PhaseColumn's kebab menu).

The project uses custom-built modals (no external modal libraries) following the `RuleFillModal.vue` pattern: a full-screen backdrop div + centered dialog div, all scoped CSS, no external component frameworks. The existing `Tabs`/`Tab` components from `@baserow/modules/core/components/` are the correct mechanism for the tabbed settings panel. Auto-save should use debounced Axios calls via the project's `KanbanService`-style service pattern.

A critical backend constraint to understand: `SLAPolicy` has only TWO fields (`phase_limit_hours`, `pipe_limit_hours`) — a single global phase limit and a single global pipe limit. The CONTEXT.md decision to show "a table listing each phase" is a UI design choice but the underlying data is still one global phase limit. The UI should reflect this accurately (one row of inputs, not per-phase rows). The planner must clarify this — either the intent is a global config table (one row) or new per-phase SLA fields must be added to the backend (scope creep risk).

**Primary recommendation:** Build Plan 12-01 (settings modal + Calendar + SLA tabs) before Plan 12-02 (Start Form tab + Phase Rules modal). Wire gear icon into KanbanFilterBar's right side. Use the existing Tabs/Tab core components for tabbed navigation. Create a new `pipeSettings.js` service for SLA/Calendar/StartForm API calls. Add Phase Rules modal trigger to PhaseColumn header.

---

## Standard Stack

### Core
| Library/Component | Version | Purpose | Why Standard |
|-------------------|---------|---------|--------------|
| Vue 3 Options API | ^3.x (Nuxt 3) | Component framework | All existing pipe components use Options API (`export default { name, components, props... }`) |
| Vuex 4 | ^4.x | State management | `this.$store.dispatch('pipe/kanban/...')` pattern established throughout |
| `@baserow/modules/core/components/Tabs.vue` | local | Tabbed navigation | Already in core, used project-wide for settings panels |
| `@baserow/modules/core/components/Tab.vue` | local | Individual tab pane | Pairs with Tabs — inject/provide pattern, registered via `tabsProvider` |
| Axios (`this.$client`) | ^1.x | HTTP requests | All services use `client.get/post/patch/put` pattern from `KanbanService` |
| `debounce` from lodash | project dep | Auto-save debouncing | Used in `KanbanFilterBar.vue` for search — same pattern for settings |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Native HTML5 drag events | browser | Field reorder in Start Form | Simpler than a library for a two-column picker; consistent with card drag pattern |
| `iconoir-*` CSS icon classes | project dep | Icons (gear, kebab, etc.) | Baserow uses Iconoir throughout (`iconoir-cancel`, `iconoir-settings`, etc.) |
| `toast/error` and `toast/success` Vuex actions | local | User feedback on save | `this.$store.dispatch('toast/error', { title, message })` used in all kanban interactions |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Native drag events for Start Form | `vuedraggable` / `SortableJS` | Vuedraggable adds a dep; native drag is sufficient for a simple two-column picker |
| Custom modal div pattern | `@baserow/modules/core/components/Modal.vue` | The core Modal.vue is large and opinionated (sidebar/sidebar-right/slots). The inline div pattern from `RuleFillModal.vue` is simpler and matches Phase 9 precedent |

**Installation:** No new npm packages needed.

---

## Architecture Patterns

### Recommended Project Structure

```
web-frontend/modules/pipe/
├── components/
│   └── kanban/
│       ├── PipeSettingsModal.vue        # NEW: modal wrapper with Tabs
│       ├── PipeSettingsCalendarTab.vue  # NEW: Work Calendar editing tab
│       ├── PipeSettingsSLATab.vue       # NEW: SLA Policy config tab
│       ├── PipeSettingsStartFormTab.vue # NEW: Start Form config tab
│       ├── PhaseRulesModal.vue          # NEW: Phase rules management modal
│       ├── KanbanFilterBar.vue          # MODIFIED: add gear icon trigger
│       └── PhaseColumn.vue             # MODIFIED: add kebab menu + "Manage Rules"
└── services/
    └── pipeSettings.js                  # NEW: SLA/Calendar/StartForm/PhaseRule calls
```

### Pattern 1: Custom Modal (div-based, no external library)
**What:** Full-screen fixed-position backdrop + centered dialog, all scoped CSS.
**When to use:** All pipe modal dialogs — consistent with `RuleFillModal.vue` and project convention.
**Example:**
```vue
<!-- Source: web-frontend/modules/pipe/components/kanban/RuleFillModal.vue -->
<template>
  <div class="pipe-settings-modal" @keydown.esc="close" tabindex="-1">
    <div class="pipe-settings-modal__backdrop" @click="close"></div>
    <div class="pipe-settings-modal__dialog" role="dialog" aria-modal="true">
      <!-- header, tabs, content, footer -->
    </div>
  </div>
</template>
```

### Pattern 2: Core Tabs/Tab Components
**What:** `<Tabs>` provides the tab header (ul/li); `<Tab title="Calendar">` wraps each tab pane.
**When to use:** Any multi-tab settings panel in the pipe module.
**Example:**
```vue
<!-- Source: web-frontend/modules/core/components/Tabs.vue + Tab.vue -->
<Tabs>
  <Tab title="Calendar">
    <PipeSettingsCalendarTab :pipe-id="pipeId" />
  </Tab>
  <Tab title="SLA">
    <PipeSettingsSLATab :pipe-id="pipeId" />
  </Tab>
  <Tab title="Start Form">
    <PipeSettingsStartFormTab :pipe-id="pipeId" />
  </Tab>
</Tabs>
```

### Pattern 3: Auto-Save with Debounce
**What:** Call debounced save on every `@change` or `@input` event; show checkmark or toast.
**When to use:** All settings inputs (Calendar, SLA) — locked decision from CONTEXT.md.
**Example:**
```javascript
// Source pattern: KanbanFilterBar.vue
import debounce from 'lodash/debounce'
created() {
  this.debouncedSave = debounce(this.save, 600)
},
beforeDestroy() {
  this.debouncedSave.cancel()
},
methods: {
  async save() {
    try {
      await PipeSettingsService(this.$client).updateWorkCalendar({ pipeId: this.pipeId, data: this.form })
      this.savedAt = Date.now()  // triggers inline checkmark
    } catch (e) {
      this.$store.dispatch('toast/error', { title: 'Save failed', message: e?.response?.data?.detail })
    }
  }
}
```

### Pattern 4: KanbanService Service Pattern
**What:** Service module exported as `(client) => ({ methodName({ params }) { return client.verb(url, body) } })`.
**When to use:** All new API calls — must follow this existing pattern.
**Example:**
```javascript
// Source: web-frontend/modules/pipe/services/kanban.js
export default (client) => ({
  getWorkCalendar({ pipeId }) {
    return client.get(`/pipe/pipes/${pipeId}/work-calendar/`)
  },
  updateWorkCalendar({ pipeId, data }) {
    return client.put(`/pipe/pipes/${pipeId}/work-calendar/`, data)
  },
  getSLAPolicy({ pipeId }) {
    return client.get(`/pipe/pipes/${pipeId}/sla-policy/`)
  },
  updateSLAPolicy({ pipeId, data }) {
    return client.put(`/pipe/pipes/${pipeId}/sla-policy/`, data)
  },
  getStartFormConfig({ pipeId }) {
    return client.get(`/pipe/pipe/${pipeId}/start-form/`)
  },
  updateStartFormConfig({ pipeId, data }) {
    return client.patch(`/pipe/pipe/${pipeId}/start-form/`, data)
  },
  listPhaseRules({ phaseId }) {
    return client.get(`/pipe/pipe/phases/${phaseId}/rules/`)
  },
  createPhaseRule({ phaseId, data }) {
    return client.post(`/pipe/pipe/phases/${phaseId}/rules/`, data)
  },
  updatePhaseRule({ phaseId, ruleId, data }) {
    return client.patch(`/pipe/pipe/phases/${phaseId}/rules/${ruleId}/`, data)
  },
  deletePhaseRule({ phaseId, ruleId }) {
    return client.delete(`/pipe/pipe/phases/${phaseId}/rules/${ruleId}/`)
  },
})
```

### Pattern 5: Gear Icon in KanbanFilterBar
**What:** Add a settings gear button at the right end of the filter bar. Clicking it sets `showSettings = true`, which conditionally renders `PipeSettingsModal`.
**When to use:** Plan 12-01.
**Example:**
```vue
<!-- KanbanFilterBar.vue — add to template right side -->
<button class="kanban-filter-bar__settings-btn" @click="$emit('open-settings')">
  <i class="iconoir-settings"></i>
</button>
```
KanbanFilterBar emits `open-settings` up to `PipeKanbanBoard`, which owns the `showSettings` boolean and renders `<PipeSettingsModal>`.

### Pattern 6: Phase Column Kebab Menu
**What:** Add a three-dot kebab button to the `PhaseColumn` header. On click, show a simple `<Context>` or inline dropdown with options including "Manage Rules". Clicking "Manage Rules" emits `manage-rules` with `phase` object up to `PipeKanbanBoard`, which renders `<PhaseRulesModal :phase="selectedPhase">`.
**When to use:** Plan 12-02.
**Note:** `PhaseColumn` currently has no kebab menu. The `@baserow/modules/core/components/Context.vue` component handles dropdown positioning and click-outside-to-close behavior. However for simplicity, an inline dropdown (v-show) following the project's CSS scoped pattern is also acceptable.

### Anti-Patterns to Avoid
- **Don't use `@baserow/modules/core/components/Modal.vue` for pipe modals:** It has sidebar slots and complex props; the inline div pattern from RuleFillModal is simpler and tested.
- **Don't add per-phase SLA fields to the UI without backend support:** `SLAPolicy` only has two fields (`phase_limit_hours`, `pipe_limit_hours`). Showing a table with one row per phase would imply per-phase individual limits — which the backend does not support. The table should show the global phase limit in one row (or the planner must scope a backend model change).
- **Don't use `default import` for service in templates:** Always call as `PipeSettingsService(this.$client).method()` inline in methods, or store the service instance in `created()`.
- **Don't import `@baserow/modules/core/components/Modal.vue` expecting the core close-button pattern to work without configuration:** It requires `open` prop and `$refs.modal.show()/hide()` calls.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Tab switching logic | Custom tab state machine | `Tabs`/`Tab` core components | Already implemented with inject/provide, DOM-order sorting |
| Click-outside-to-close dropdown | Custom addEventListener | `@baserow/modules/core/components/Context.vue` | Handles portaling to body, viewport overflow, scroll/resize close |
| Toast notifications | Custom alert/flash | `this.$store.dispatch('toast/error', { title, message })` | Existing Vuex pattern used throughout the kanban UI |
| Debounce | Manual setTimeout | `lodash/debounce` | Already a project dependency, used in KanbanFilterBar |

---

## Common Pitfalls

### Pitfall 1: SLA API URL Prefix Inconsistency
**What goes wrong:** Using `/pipe/pipe/{id}/work-calendar/` when the actual URL is `/pipe/pipes/{id}/work-calendar/` (plural `pipes`).
**Why it happens:** The SLA urls.py uses `pipes/<int:pipe_id>/` (plural) while phase/card urls use `pipe/<int:pipe_id>/` (singular). These two patterns coexist.
**How to avoid:** Verify by reading `backend/src/baserow/contrib/pipe/api/sla/urls.py` — paths are `pipes/<int:pipe_id>/work-calendar/` and `pipes/<int:pipe_id>/sla-policy/`.
**Warning signs:** 404 from API calls in the frontend when testing.

### Pitfall 2: SLAPolicy is Pipe-Wide, Not Per-Phase
**What goes wrong:** Building a UI table with one row per phase each having independent SLA limits, then discovering the backend model has only one `phase_limit_hours` (a global limit applied to all phases equally) and one `pipe_limit_hours`.
**Why it happens:** The CONTEXT.md decision described "a table listing each phase" which could be misread as per-phase individual limits.
**How to avoid:** The planner must decide: (a) show the global phase limit displayed once (not per-phase), or (b) add a new `PhaseSLALimit` model to the backend. Option (a) is safe and within scope; option (b) is a backend model change and extends scope.
**Warning signs:** Frontend sending `{ phase_id: X, limit_hours: Y }` to the SLA API, which has no such field.

### Pitfall 3: Working Days Indices
**What goes wrong:** `WorkCalendar.working_days` stores ISO weekday integers where `0=Monday, 6=Sunday`. A UI that maps `0=Sunday` (JavaScript `Date.getDay()` convention) will save wrong values.
**Why it happens:** Python's ISO standard and JavaScript's `Date.getDay()` differ.
**How to avoid:** The Calendar tab must use `['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']` mapped to `[0, 1, 2, 3, 4, 5, 6]` explicitly. Never derive from `new Date().getDay()`.

### Pitfall 4: StartForm field_options Array Order
**What goes wrong:** Saving `field_options` as an object/map instead of an ordered array, breaking the drag-to-reorder functionality.
**Why it happens:** Decision from 06-01: "field_options JSONField array order IS the form field order — no separate order column needed". The backend stores `[{"field_id": 1, "help_text": "..."}, {"field_id": 3}]` as an array where position = order.
**How to avoid:** Maintain `field_options` as a reactive array in component state, splice/push for add/remove, mutate order directly. Never convert to `{[fieldId]: options}` object.
**Warning signs:** After dragging, re-fetching from API shows original order (reorder not persisted).

### Pitfall 5: Gear Icon Placement in KanbanFilterBar
**What goes wrong:** Adding the gear icon as a child of `PipeSettingsModal` (which creates the modal) vs. in `KanbanFilterBar` (which only emits the event).
**Why it happens:** KanbanFilterBar doesn't currently receive `pipeId` as a prop — it reads filters from the store. The modal needs `pipeId`.
**How to avoid:** `KanbanFilterBar` emits `open-settings`. `PipeKanbanBoard` catches it and renders `<PipeSettingsModal :pipe-id="pipeId" v-if="showSettings" @close="showSettings = false" />`. PipeKanbanBoard already has `pipeId` as a prop.

### Pitfall 6: PhaseRulesModal — Only One Rule Type (RequiredFieldRule) Exists
**What goes wrong:** Building a condition builder UI that expects multiple rule types, finding only `RequiredFieldRule` is registered.
**Why it happens:** The `PhaseRule` model is polymorphic (has `content_type` + `PolymorphicContentTypeMixin`), but only one concrete subtype (`RequiredFieldRule`) has been implemented.
**How to avoid:** Phase 12 should implement Phase Rules UI for `RequiredFieldRule` only. The UI should be simple: pick a field (dropdown of pipe fields), pick direction (forward/any). The inline expansion card should show exactly these two inputs, not a generic condition builder.
**Warning signs:** Trying to do `rule_type_registry.getAll()` and finding only one type — that's correct, just design for it.

---

## Code Examples

Verified patterns from existing codebase:

### Backend API Endpoints for Phase 12

```
# Work Calendar
GET  /api/pipe/pipes/{pipe_id}/work-calendar/
PUT  /api/pipe/pipes/{pipe_id}/work-calendar/   (partial update supported)

# SLA Policy
GET  /api/pipe/pipes/{pipe_id}/sla-policy/
PUT  /api/pipe/pipes/{pipe_id}/sla-policy/   (partial update, triggers sla_check_task.delay())

# Start Form Config
GET   /api/pipe/pipe/{pipe_id}/start-form/
PATCH /api/pipe/pipe/{pipe_id}/start-form/

# Phase Rules
GET    /api/pipe/pipe/phases/{phase_id}/rules/
POST   /api/pipe/pipe/phases/{phase_id}/rules/
PATCH  /api/pipe/pipe/phases/{phase_id}/rules/{rule_id}/
DELETE /api/pipe/pipe/phases/{phase_id}/rules/{rule_id}/
```

Note the inconsistency: SLA uses `pipes/` (plural) while all other endpoints use `pipe/` (singular).

### WorkCalendar Serializer Fields

```python
# Source: backend/src/baserow/contrib/pipe/api/sla/serializers.py
fields = ["id", "timezone", "work_start", "work_end", "working_days", "state_subdiv", "custom_holidays"]
# working_days: [0, 1, 2, 3, 4]  (0=Mon, 6=Sun)
# work_start / work_end: "HH:MM:SS" time strings
# custom_holidays: [{"name": "Carnival", "date": "2026-02-16"}] — structure not enforced by serializer
```

### SLAPolicy Serializer Fields

```python
# Source: backend/src/baserow/contrib/pipe/api/sla/serializers.py
fields = ["id", "phase_limit_hours", "pipe_limit_hours"]
# Both are nullable PositiveIntegerField
# Values are in business hours (not days)
# bh/bd conversion: 1 bd = 9 bh (09:00-18:00 default calendar)
```

### StartForm Serializer Fields

```python
# Source: backend/src/baserow/contrib/pipe/api/start_form/serializers.py
# StartFormSerializer: id, pipe_id, title, description, field_options, public, token
# StartFormUpdateSerializer (PATCH): title, description, field_options, public
# field_options = [{"field_id": 1, "help_text": ""}]  -- array order = display order
```

### PhaseRule Serializer Fields

```python
# Source: backend/src/baserow/contrib/pipe/api/phase_rules/serializers.py
# CreatePhaseRuleSerializer: type (required), field_id, direction, is_active
# UpdatePhaseRuleSerializer: is_active, direction, field_id (all optional)
# RequiredFieldRuleSerializer: id, type, is_active, created_on, updated_on, field_id, direction
# direction choices: "forward" | "any"
```

### Modal Open Pattern (PipeKanbanBoard)

```vue
<!-- Source pattern: PipeKanbanBoard.vue RuleFillModal usage -->
<PipeSettingsModal
  v-if="showSettings"
  :pipe-id="pipeId"
  @close="showSettings = false"
/>
<PhaseRulesModal
  v-if="rulesPhase"
  :phase="rulesPhase"
  :pipe-id="pipeId"
  @close="rulesPhase = null"
/>
```

### i18n Pattern

```javascript
// Source: web-frontend/modules/pipe/locales/en.json
// Add new keys to en.json (and matching empty strings in all other locale files: de, es, fr, it, ko, nl, pl, uk)
{
  "pipeSettings": {
    "title": "Pipe Settings",
    "tabCalendar": "Calendar",
    "tabSLA": "SLA",
    "tabStartForm": "Start Form",
    "saved": "Saved",
    "saveError": "Failed to save settings"
  },
  "phaseRules": {
    "title": "Phase Rules",
    "addRule": "Add rule",
    "noRules": "No rules configured",
    "requiredField": "Required field",
    "direction": "Direction",
    "forward": "Forward only",
    "any": "Any direction"
  }
}
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| API-only SLA/Calendar config | Frontend UI settings panel | Phase 12 | Admins no longer need API access to configure SLA |
| No Phase Rule UI | Kebab menu + PhaseRulesModal | Phase 12 | Admins can manage rules without direct API calls |
| Start Form config via API only | Settings modal Start Form tab | Phase 12 | Admins can build start forms visually |

---

## Open Questions

1. **SLA Policy — Global vs Per-Phase UI**
   - What we know: `SLAPolicy` has one `phase_limit_hours` (global) and one `pipe_limit_hours`. The CONTEXT.md describes "a table listing each phase with columns for Phase time limit and Total pipe time limit".
   - What's unclear: Does the user want one row per phase (implying per-phase individual limits), or one global row? If per-phase, the backend needs a new `PhaseSLALimit` model — which is scope creep.
   - Recommendation: Planner should clarify this. Safe interpretation: render one row in the table for the global phase limit and one column for the global pipe limit — not one row per phase. If per-phase is truly intended, flag as backend scope addition and treat as a task within Plan 12-01.

2. **Gear Icon Placement**
   - What we know: CONTEXT says "gear icon on the kanban board header". The current "header" area is `KanbanFilterBar.vue`, which is a white bar with search + sort.
   - What's unclear: Whether "board header" means the filter bar or a new top header section.
   - Recommendation: Add gear icon to the right side of `KanbanFilterBar`. This is the most natural board-level control placement. KanbanFilterBar emits `open-settings` up to PipeKanbanBoard.

3. **KanbanFilterBar pipeId access**
   - What we know: `KanbanFilterBar` currently has no props — it reads from Vuex store.
   - What's unclear: Whether to pass `pipeId` as a prop to KanbanFilterBar or read it from `this.$store.state['pipe/kanban'].pipeId`.
   - Recommendation: Read from `this.$store.state['pipe/kanban'].pipeId` — consistent with how KanbanFilterBar already accesses the store. No prop needed.

4. **SLA unit conversion (bh vs bd) at the API level**
   - What we know: The API stores only hours (`phase_limit_hours`). The UI should show bh/bd options.
   - What's unclear: Whether to convert at the UI layer (bd → hours multiply by 9) or add a new API field for units.
   - Recommendation: Convert at the UI layer. Business day = 9 business hours (default calendar 09:00-18:00). Store the converted hours to the API. This is the simplest approach without backend changes.

---

## Sources

### Primary (HIGH confidence)
- Direct codebase inspection (all file paths cited below) — HIGH confidence, codebase is the source of truth

**Files inspected:**
- `backend/src/baserow/contrib/pipe/models.py` — WorkCalendar, SLAPolicy, StartForm, PhaseRule, RequiredFieldRule models
- `backend/src/baserow/contrib/pipe/api/sla/views.py` — WorkCalendarView, SLAPolicyView
- `backend/src/baserow/contrib/pipe/api/sla/serializers.py` — WorkCalendarSerializer, SLAPolicySerializer
- `backend/src/baserow/contrib/pipe/api/sla/urls.py` — URL patterns (note: `pipes/` plural prefix)
- `backend/src/baserow/contrib/pipe/api/start_form/views.py` — StartFormConfigView
- `backend/src/baserow/contrib/pipe/api/start_form/serializers.py` — StartFormSerializer, StartFormUpdateSerializer
- `backend/src/baserow/contrib/pipe/api/phase_rules/views.py` — PhaseRuleListView, PhaseRuleView
- `backend/src/baserow/contrib/pipe/api/phase_rules/serializers.py` — CreatePhaseRuleSerializer, RequiredFieldRuleSerializer
- `backend/src/baserow/contrib/pipe/api/urls.py` — Full URL registry
- `web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue` — Board component structure
- `web-frontend/modules/pipe/components/kanban/PhaseColumn.vue` — Phase column structure (no kebab menu yet)
- `web-frontend/modules/pipe/components/kanban/KanbanFilterBar.vue` — Filter bar (gear icon goes here)
- `web-frontend/modules/pipe/components/kanban/RuleFillModal.vue` — Modal pattern to replicate
- `web-frontend/modules/pipe/services/kanban.js` — Service pattern to follow
- `web-frontend/modules/pipe/locales/en.json` — i18n structure
- `web-frontend/modules/pipe/plugin.js` — Store registration pattern
- `web-frontend/modules/pipe/store/kanban.js` — Store state (pipeId accessible as `state.pipeId`)
- `web-frontend/modules/core/components/Tabs.vue` — Core tab component
- `web-frontend/modules/core/components/Tab.vue` — Core tab pane component
- `web-frontend/modules/core/components/Modal.vue` — Core modal (NOT recommended for pipe use)
- `web-frontend/modules/core/components/Context.vue` — Dropdown/context menu component

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries are already in use; no new dependencies
- Architecture: HIGH — patterns extracted directly from existing codebase
- Pitfalls: HIGH — the SLA URL prefix inconsistency and per-phase SLA confusion are verified against actual code
- Open questions: MEDIUM — items that require planner judgment, not research gaps

**Research date:** 2026-02-27
**Valid until:** 2026-03-29 (30 days — stable codebase, no fast-moving external dependencies)
