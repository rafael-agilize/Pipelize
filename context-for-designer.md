# Pipe Module — Design Context

This document maps every route, page, and component in the Pipe feature so a designer knows exactly where to look when improving the UI/UX.

## How to Access

- **App URL:** `http://localhost:3900`
- **Login:** any workspace user (e.g. `rafa.viana@gmail.com` / `senha123`)
- Pipes appear in the left sidebar under the "Pipes" section

---

## Frontend Routes

| Route | File | Auth | Description |
|-------|------|------|-------------|
| `/pipe/:pipeId` | `pages/pipe/[pipeId].vue` | Yes (layout: `app`) | Main kanban board for a pipe |
| `/start-form/:token` | `pages/startForm.vue` | No (bare page) | Public guest submission form |

All frontend files live under `web-frontend/modules/pipe/`.

---

## Screens & Key Components

### 1. Kanban Board (`/pipe/:pipeId`)

The main working screen. Renders `PipeKanbanBoard.vue`.

```
┌─────────────────────────────────────────────────────────┐
│ KanbanFilterBar                                         │
│  [Search cards...]  [Order ▾]                           │
├──────────┬──────────┬──────────┬──────────┬─────────────┤
│ Phase    │ Phase    │ Phase    │ Phase    │ + Add phase  │
│ Column   │ Column   │ Column   │ Column   │             │
│          │          │          │          │             │
│ ┌──────┐ │ ┌──────┐ │          │          │             │
│ │Card  │ │ │Card  │ │          │          │             │
│ │Item  │ │ │Item  │ │          │          │             │
│ └──────┘ │ └──────┘ │          │          │             │
│ ┌──────┐ │          │          │          │             │
│ │Card  │ │          │          │          │             │
│ │Item  │ │          │          │          │             │
│ └──────┘ │          │          │          │             │
└──────────┴──────────┴──────────┴──────────┴─────────────┘
```

**Components involved:**

| Component | File | What it does |
|-----------|------|--------------|
| `PipeKanbanBoard` | `components/kanban/PipeKanbanBoard.vue` | Board wrapper — drag-and-drop cards between phases, phase reorder, add phase form |
| `PhaseColumn` | `components/kanban/PhaseColumn.vue` | Single column — header with phase name, card count, late/expired counters, drag handle, card list |
| `PipeCardItem` | `components/kanban/PipeCardItem.vue` | Individual card — shows card number, title (first field value), SLA badge, assignee avatar, comment count |
| `KanbanFilterBar` | `components/kanban/KanbanFilterBar.vue` | Top bar — text search, sort dropdown (Order, Card #, Created, Updated) |
| `CardPreviewPopover` | `components/kanban/CardPreviewPopover.vue` | Appears on card hover — shows card title, SLA status, field preview |

### 2. Card Detail Panel (slide-over on card click)

Opens when clicking a card. Slides in from the right.

```
                          ┌─────────────────────────┐
                          │ #6              ×        │
                          │                          │
                          │ Card Title               │
                          │                          │
                          │ ● On time    20h 21m     │
                          │ Phase deadline  Feb 27    │
                          │ Pipe deadline   Mar 3     │
                          │ ── SLA Timeline ──       │
                          │ • Phase A → Phase B      │
                          │                          │
                          │ ── FIELDS ──             │
                          │ Title *        value     │
                          │ Priority       value     │
                          │ + Add field              │
                          │                          │
                          │ ── ACTIVITY ──           │
                          │ [comment box]            │
                          │ Timeline entries...      │
                          └─────────────────────────┘
```

| Component | File | What it does |
|-----------|------|--------------|
| `CardDetailPanel` | `components/kanban/CardDetailPanel.vue` | Full card detail — SLA section (badge, deadlines, time remaining, phase transition timeline), editable fields, comments, history |
| `SLABadge` | `components/kanban/SLABadge.vue` | Colored dot: green (on_time), amber (approaching), yellow-orange (late), red (expired) |
| `CardDetailTimeline` | `components/kanban/CardDetailTimeline.vue` | Merged history + comments timeline |
| `AddFieldInline` | `components/kanban/AddFieldInline.vue` | Inline form to add a new field to the pipe |
| `RuleFillModal` | `components/kanban/RuleFillModal.vue` | Modal that appears when moving a card to a phase with rules — requires filling rule fields |

### 3. Public Start Form (`/start-form/:token`)

Standalone public page. No sidebar, no header.

```
┌─────────────────────────────────────────┐
│                                         │
│         [Pipe Name]                     │
│         Description text                │
│                                         │
│  ┌───────────────────────────────────┐  │
│  │ Field Label *                     │  │
│  │ [input]                           │  │
│  │                                   │  │
│  │ Field Label                       │  │
│  │ [input]                           │  │
│  │                                   │  │
│  │ [Submit]                          │  │
│  └───────────────────────────────────┘  │
│                                         │
│         Powered by Baserow              │
└─────────────────────────────────────────┘
```

| Component | File | What it does |
|-----------|------|--------------|
| `startForm.vue` | `pages/startForm.vue` | Page — fetches form metadata via public token, renders fields, handles submit |
| `StartFormGuestField` | `components/StartFormGuestField.vue` | Dynamic field input — renders text, number, select, date, etc. based on field type |
| `StartFormSubmitted` | `components/StartFormSubmitted.vue` | Success screen after submission |
| `StartFormPoweredBy` | `components/StartFormPoweredBy.vue` | Baserow attribution footer |

### 4. Sidebar Integration

Pipes appear in the app sidebar under a "Pipes" group heading.

| Component | File | What it does |
|-----------|------|--------------|
| `SidebarComponentPipe` | `components/sidebar/SidebarComponentPipe.vue` | Sidebar list item — pipe name, click navigates to `/pipe/{id}` |
| `ApplicationContext` | `components/application/ApplicationContext.vue` | Context wrapper for pipe application |
| `PipeApplicationType` | `applicationTypes.js` | Registers pipe as application type — icon: `iconoir-git-fork`, order: 30 |

---

## Custom Field Types

These render in both the kanban cards and the card detail panel.

| Field Type | Cell Component | Edit Component | Description |
|------------|---------------|----------------|-------------|
| Currency | `fields/CurrencyFieldCell.vue` | `fields/CurrencyRowEditField.vue` | Currency value with locale formatting |
| Assignee | `fields/AssigneeSelectFieldCell.vue` | `fields/AssigneeSelectRowEditField.vue` | Single user selector |
| CPF | `fields/CPFFieldCell.vue` | `fields/CPFRowEditField.vue` | Brazilian CPF number with mask |
| CNPJ | `fields/CNPJFieldCell.vue` | `fields/CNPJRowEditField.vue` | Brazilian CNPJ number with mask |
| Connector | `fields/ConnectorFieldCell.vue` | `fields/ConnectorRowEditField.vue` | External connector reference |

---

## Backend API Endpoints

Base URL: `http://localhost:9000/api/pipe/`

### Kanban Board
| Method | Path | Description |
|--------|------|-------------|
| GET | `/pipe/{pipe_id}/kanban/` | Full board state (phases + cards + fields) |

### Phases
| Method | Path | Description |
|--------|------|-------------|
| GET | `/pipe/{pipe_id}/phases/` | List phases |
| POST | `/pipe/{pipe_id}/phases/` | Create phase |
| PATCH | `/pipe/phases/{phase_id}/` | Update phase |
| DELETE | `/pipe/phases/{phase_id}/` | Delete phase |
| POST | `/pipe/{pipe_id}/phases/order/` | Reorder phases |

### Cards
| Method | Path | Description |
|--------|------|-------------|
| GET | `/pipe/{pipe_id}/phases/{phase_id}/cards/` | List cards in phase |
| POST | `/pipe/{pipe_id}/phases/{phase_id}/cards/` | Create card |
| GET | `/pipe/cards/{card_id}/` | Card detail |
| PATCH | `/pipe/cards/{card_id}/` | Update card data |
| DELETE | `/pipe/cards/{card_id}/` | Delete card |
| POST | `/pipe/cards/{card_id}/move/` | Move card to phase |
| GET | `/pipe/cards/{card_id}/history/` | Card history |
| GET | `/pipe/cards/{card_id}/comments/` | Card comments |
| POST | `/pipe/cards/{card_id}/comments/` | Add comment |

### Fields
| Method | Path | Description |
|--------|------|-------------|
| GET | `/pipe/{pipe_id}/fields/` | List fields |
| POST | `/pipe/{pipe_id}/fields/` | Create field |
| PATCH | `/pipe/fields/{field_id}/` | Update field |
| DELETE | `/pipe/fields/{field_id}/` | Delete field |

### Phase Rules
| Method | Path | Description |
|--------|------|-------------|
| GET | `/pipe/phases/{phase_id}/rules/` | List rules |
| POST | `/pipe/phases/{phase_id}/rules/` | Create rule |
| PATCH | `/pipe/phases/{phase_id}/rules/{rule_id}/` | Update rule |
| DELETE | `/pipe/phases/{phase_id}/rules/{rule_id}/` | Delete rule |

### Start Form
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/pipe/{pipe_id}/start-form/` | Yes | Get form config |
| PATCH | `/pipe/{pipe_id}/start-form/` | Yes | Update form config |
| POST | `/pipe/{pipe_id}/start-form/submit/` | Yes | Submit (authenticated) |
| GET | `/pipe/start-form/{token}/` | No | Get public form metadata |
| POST | `/pipe/start-form/{token}/submit/` | No | Submit (guest, rate-limited) |

### SLA Settings
| Method | Path | Description |
|--------|------|-------------|
| GET | `/pipes/{pipe_id}/work-calendar/` | Get work calendar |
| PUT | `/pipes/{pipe_id}/work-calendar/` | Update work calendar |
| GET | `/pipes/{pipe_id}/sla-policy/` | Get SLA policy |
| PUT | `/pipes/{pipe_id}/sla-policy/` | Update SLA policy |

---

## State Management

**Vuex store:** `pipe/kanban` (in `store/kanban.js`)

Key state shape:
```
pipeId          — current pipe ID
phases[]        — ordered phase objects {id, name, order, is_done_phase}
stacks{}        — { [phase_id]: {count, late_count, expired_count, results[], loading} }
fields[]        — pipe field definitions
draggingCard    — currently dragged card (for DnD)
filters{}       — active filters
orderBy         — current sort (default: "order")
boardLoading    — loading flag
```

---

## Real-Time Events

WebSocket events registered in `realtime.js`:

| Event | Effect |
|-------|--------|
| `card_phase_changed` | Moves card between columns instantly |
| `card_created` | Adds card to the correct column |
| `card_updated` | Updates card data in place |
| `card_deleted` | Removes card from column |

---

## Directory Map

```
web-frontend/modules/pipe/
├── pages/
│   ├── pipe/[pipeId].vue          ← Kanban board
│   └── startForm.vue              ← Public form
├── components/
│   ├── kanban/
│   │   ├── PipeKanbanBoard.vue    ← Board wrapper
│   │   ├── PhaseColumn.vue        ← Column
│   │   ├── PipeCardItem.vue       ← Card
│   │   ├── CardDetailPanel.vue    ← Detail slide-over
│   │   ├── CardPreviewPopover.vue ← Hover preview
│   │   ├── CardDetailTimeline.vue ← History timeline
│   │   ├── KanbanFilterBar.vue    ← Search/sort
│   │   ├── RuleFillModal.vue      ← Rule modal
│   │   ├── SLABadge.vue           ← SLA dot badge
│   │   └── AddFieldInline.vue     ← Add field form
│   ├── fields/                    ← Field type components
│   ├── sidebar/
│   │   └── SidebarComponentPipe.vue
│   ├── application/
│   │   └── ApplicationContext.vue
│   ├── StartFormGuestField.vue
│   ├── StartFormSubmitted.vue
│   └── StartFormPoweredBy.vue
├── services/
│   ├── kanban.js                  ← API client
│   └── startForm.js               ← Public form API
├── store/kanban.js                ← Vuex store
├── applicationTypes.js            ← App type registration
├── plugin.js                      ← Plugin setup
├── fieldTypes.js                  ← Field type registry
├── realtime.js                    ← WebSocket handlers
├── module.js                      ← Nuxt module
└── locales/en.json                ← i18n strings
```
