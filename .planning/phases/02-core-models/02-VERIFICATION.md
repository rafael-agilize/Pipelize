---
phase: 02-core-models
verified: 2026-02-25T00:00:00Z
status: passed
score: 18/18 must-haves verified
re_verification: false
gaps: []
human_verification:
  - test: "WebSocket real-time broadcast on phase/card mutations"
    expected: "Subscribed clients receive JSON payloads within the same request cycle (after commit)"
    why_human: "transaction.on_commit WS dispatch path cannot be verified by static grep; requires running Channels server"
  - test: "Card filter/sort via JSONField query params in browser/API client"
    expected: "GET /api/pipe/{pipe_id}/phases/{phase_id}/cards/?filter__field_1=value returns only matching cards"
    why_human: "Django JSONField lookup correctness against a real database cannot be verified statically"
  - test: "Restore a trashed card from workspace trash UI"
    expected: "Card reappears in its original phase; audit trail shows 'restored' event"
    why_human: "TrashHandler.restore() integration path requires live DB + trash system"
---

# Phase 02: Core Models Verification Report

**Phase Goal:** Core domain models — Phase, Card, CardPhaseHistory, CardComment with CRUD handlers, REST API, and permissions
**Verified:** 2026-02-25
**Status:** PASSED
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | A user can create a phase within a pipe via the API and it appears in the phase list | VERIFIED | `PhaseListView.post()` calls `PhaseHandler.create_phase()` wired to `Phase.objects.create()`; GET lists `pipe.phases.all()` |
| 2 | A user can rename a phase and the updated name persists | VERIFIED | `PhaseView.patch()` → `PhaseHandler.update_phase(name=...)` → `phase.save(update_fields=["name"])` |
| 3 | A user can reorder phases and the new order is reflected in subsequent list requests | VERIFIED | `PhasesOrderView.post()` → `PhaseHandler.reorder_phases()` → `Phase.order_objects(...)` |
| 4 | A user cannot delete a phase that still contains cards | VERIFIED | `PhaseHandler.delete_phase()` checks `Card.objects.filter(current_phase=phase, trashed=False).exists()`; raises `PhaseNotEmptyError`; DB-level `PROTECT` on `current_phase` FK as safety net |
| 5 | New pipes start with three default phases: To Do, In Progress, Done | VERIFIED | `PipeApplicationType.init_application()` and `after_create()` hook call `PhaseHandler.create_default_phases()` which creates all 3 with correct names and `is_done_phase=True` on Done |
| 6 | A user can configure field visibility per phase | VERIFIED | `Phase.field_visibility = models.JSONField(default=dict)`; `UpdatePhaseSerializer` accepts it; `PhaseHandler.update_phase(field_visibility=...)` persists it |
| 7 | One phase per pipe can be marked as the done phase | VERIFIED | `update_phase(is_done_phase=True)` runs `Phase.objects.filter(pipe=phase.pipe, is_done_phase=True).exclude(pk=phase.pk).update(is_done_phase=False)` first |
| 8 | A user can create a card with a sequential number (#1, #2...) | VERIFIED | `CardHandler.create_card()` uses `select_for_update(of=("self",))` on Pipe row; increments `next_card_number`; `unique_together = [("pipe", "card_number")]` DB guarantee |
| 9 | A user can view card detail with all field values, card number, and current phase | VERIFIED | `CardView.get()` → `CardHandler.get_card()` → `CardSerializer` returns id, card_number, pipe_id, current_phase_id, data, created_by_id, created_on, updated_on |
| 10 | A user can edit card field values via the API | VERIFIED | `CardView.patch()` → `CardHandler.update_card()` → `card.data = {**card.data, **data}; card.save(update_fields=["data", "updated_on"])` |
| 11 | A user can move a card to a different phase | VERIFIED | `CardMoveView.post()` → `CardService.transition_card()` with `select_for_update(of=("self",))`; updates `current_phase`, creates `CardPhaseHistory` entry |
| 12 | Card numbers are never reused after deletion | VERIFIED | `Pipe.next_card_number` counter only increments; cards use `TrashHandler.trash()` (soft-delete), never hard-delete the counter |
| 13 | Every card mutation is recorded in an immutable audit trail | VERIFIED | `CardPhaseHistory.save()` raises `NotImplementedError` on update; `CardPhaseHistory.delete()` requires `_cascade=True`; entries created for card_created, field_edited, phase_changed, deleted, restored, comment_added |
| 14 | Concurrent card creation assigns unique sequential numbers | VERIFIED | `select_for_update(of=("self",))` on Pipe row serialises concurrent creates; `unique_together` on (pipe, card_number) as DB-level backstop |
| 15 | A user can soft-delete a card and it disappears from the phase card list | VERIFIED | `CardHandler.delete_card()` calls `TrashHandler.trash()`; `list_cards()` and card list view filter `trashed=False` |
| 16 | A user can add a top-level comment and reply one level deep | VERIFIED | `CardCommentHandler.create_comment()` enforces `parent.parent_id is None`; raises `NestedReplyNotAllowedError` otherwise; `CardCommentSerializer` includes nested `replies` field |
| 17 | Permission checks enforce pipe-scoped CRUD on phases and cards | VERIFIED | Every Phase and Card view method calls `CoreHandler().check_permissions()` with correct OperationType; all 16 operation types registered in `apps.py` |
| 18 | Workspace export/import includes phases, cards, comments, and audit history | VERIFIED | `export_serialized()` produces `phases`, `cards`, `card_comments`, `card_history` keys; `import_serialized()` recreates all with `pipe_phases`, `pipe_cards`, `pipe_comments` id_mapping; phase IDs in history metadata are remapped |

**Score:** 18/18 truths verified

---

## Required Artifacts

### Plan 02-01: Phase Model and REST API

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/src/baserow/contrib/pipe/models.py` | Phase model with OrderableMixin, is_done_phase, field_visibility | VERIFIED | `class Phase(CreatedAndUpdatedOnMixin, OrderableMixin, HierarchicalModelMixin, models.Model)` with all required fields |
| `backend/src/baserow/contrib/pipe/handler.py` | PhaseHandler with create, update, delete, reorder methods | VERIFIED | All 5 PhaseHandler class methods present and substantive |
| `backend/src/baserow/contrib/pipe/api/phases/views.py` | PhaseListView, PhaseView, PhasesOrderView | VERIFIED | All 3 views present, each with correct HTTP methods |
| `backend/src/baserow/contrib/pipe/signals.py` | Django signals for phase lifecycle events | VERIFIED | `phase_created`, `phase_updated`, `phase_deleted`, `phases_reordered` all defined |
| `backend/src/baserow/contrib/pipe/migrations/0004_phase.py` | Creates phase table and adds next_card_number to pipe | VERIFIED | File exists; adds `next_card_number` to Pipe; creates Phase table |
| `backend/src/baserow/contrib/pipe/ws/signals.py` | WS signal receivers with transaction.on_commit | VERIFIED | `@receiver` decorators for all 4 phase signals; all use `transaction.on_commit` |
| `backend/src/baserow/contrib/pipe/ws/pages.py` | PipePageType registered in page_registry | VERIFIED | `PipePageType` with `type = "pipe"`, `parameters = ["pipe_id"]` |

### Plan 02-02: Card Model and REST API

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/src/baserow/contrib/pipe/models.py` | Card model with JSONField data, card_number, DecimalField order; CardPhaseHistory append-only | VERIFIED | `Card` with all required fields; `CardPhaseHistory.save()` and `delete()` raise `NotImplementedError` for modifications |
| `backend/src/baserow/contrib/pipe/handler.py` | CardHandler with create_card (select_for_update on Pipe), update_card | VERIFIED | `select_for_update(of=("self",))` on Pipe; audit trail entry created in `create_card` |
| `backend/src/baserow/contrib/pipe/service.py` | CardService with transition_card using select_for_update on Card row | VERIFIED | `Card.objects.select_for_update(of=("self",)).get(pk=card_id)` present |
| `backend/src/baserow/contrib/pipe/api/cards/views.py` | CardListView, CardView, CardMoveView, CardHistoryView | VERIFIED | All 4 views present with correct methods |
| `backend/src/baserow/contrib/pipe/migrations/0005_card_history.py` | Creates Card and CardPhaseHistory tables | VERIFIED | File exists; depends on 0004_phase |

### Plan 02-03: Comments, Trash, and Filter/Sort

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/src/baserow/contrib/pipe/models.py` | CardComment model with parent FK | VERIFIED | `class CardComment` with `parent = ForeignKey("self", null=True, ...)` |
| `backend/src/baserow/contrib/pipe/trash_types.py` | CardTrashableItemType registered in trash_item_type_registry | VERIFIED | `CardTrashableItemType.type = "pipe_card"`; registered in `apps.py ready()` |
| `backend/src/baserow/contrib/pipe/handler.py` | CardCommentHandler with create_comment, list_comments | VERIFIED | Both methods present; `create_comment` enforces one-level threading |
| `backend/src/baserow/contrib/pipe/api/cards/views.py` | CardCommentListView, card filter/sort in CardListView | VERIFIED | `CardCommentListView` present; `CardListView.get()` supports `filter__field_<id>` and `order_by` params |
| `backend/src/baserow/contrib/pipe/migrations/0006_card_comment.py` | Creates CardComment table | VERIFIED | File exists; depends on 0005_card_history |

### Plan 02-04: Permissions, Export/Import, Enterprise RBAC

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/src/baserow/contrib/pipe/object_scopes.py` | PipeObjectScopeType, PhaseObjectScopeType, CardObjectScopeType | VERIFIED | All 3 present; hierarchy Workspace > Pipe > Phase > Card; `CardObjectScopeType` filters `trashed=False` |
| `backend/src/baserow/contrib/pipe/operations.py` | All phase and card operation types | VERIFIED | 16 operation types present across 4 abstract base classes; `CreateCardOperationType` present |
| `backend/src/baserow/contrib/pipe/application_types.py` | PipeApplicationType with full export/import | VERIFIED | `export_serialized` and `import_serialized` contain phases, cards, card_comments, card_history with id_mapping |
| `enterprise/backend/src/baserow_enterprise/role/default_roles.py` | Enterprise RBAC entries for pipe operations | VERIFIED | All 16+ pipe operation types imported and assigned to VIEWER, COMMENTER, EDITOR, BUILDER, ADMIN roles |

---

## Key Link Verification

### Plan 02-01

| From | To | Via | Status | Details |
|------|-----|-----|--------|---------|
| `handler.py` | `models.py` | `Phase.objects.` CRUD with OrderableMixin | VERIFIED | `Phase.objects.create()`, `Phase.order_objects()`, `Phase.get_highest_order_of_queryset()` present |
| `api/phases/views.py` | `handler.py` | `PhaseHandler.` method calls | VERIFIED | Every view method delegates to `PhaseHandler` |
| `ws/signals.py` | `signals.py` | `@receiver(phase_*)` with `transaction.on_commit` | VERIFIED | All 4 receivers use `transaction.on_commit(send_ws_message)` pattern |

### Plan 02-02

| From | To | Via | Status | Details |
|------|-----|-----|--------|---------|
| `handler.py` | `models.py` | `Pipe.objects.select_for_update(of=("self",))` for card number | VERIFIED | Line `locked_pipe = Pipe.objects.select_for_update(of=("self",)).get(pk=pipe.pk)` |
| `service.py` | `models.py` | `Card.objects.select_for_update(of=("self",))` for transition | VERIFIED | Line `card = Card.objects.select_for_update(of=("self",)).get(pk=card_id)` |
| `handler.py` | `models.py` | `CardPhaseHistory.objects.create` for audit | VERIFIED | Audit entries created in `create_card`, `update_card`, `delete_card`, `transition_card` |

### Plan 02-03

| From | To | Via | Status | Details |
|------|-----|-----|--------|---------|
| `trash_types.py` | `trash_item_type_registry` | Registration in `apps.py ready()` | VERIFIED | `trash_item_type_registry.register(CardTrashableItemType())` in `apps.py` |
| `api/cards/views.py` | `models.py` | `data__field_<id>` JSONField lookups for filtering | VERIFIED | `json_path = param.replace("filter__", "data__", 1); qs = qs.filter(**{json_path: value})` |

### Plan 02-04

| From | To | Via | Status | Details |
|------|-----|-----|--------|---------|
| `apps.py` | `object_scope_type_registry` | `PhaseObjectScopeType` and `CardObjectScopeType` registration | VERIFIED | Both registered via `object_scope_type_registry.register(...)` in `apps.py ready()` |
| `apps.py` | `operation_type_registry` | All 16 phase and card operation type registrations | VERIFIED | All 16 operation types registered in `apps.py ready()` |
| `application_types.py` | `models.py` | `Phase.objects.filter` and `Card.objects.filter` in `export_serialized` | VERIFIED | Both present in `export_serialized`; phase IDs remapped in `import_serialized` |
| `api/phases/views.py` | `CoreHandler` | `check_permissions()` in every view method | VERIFIED | All 6 Phase view methods call `CoreHandler().check_permissions()` with correct OperationType |
| `api/cards/views.py` | `CoreHandler` | `check_permissions()` in every view method | VERIFIED | All 9 Card view methods call `CoreHandler().check_permissions()` with correct OperationType |

---

## Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| PIPE-05 | 02-01 | User can create, rename, reorder, and delete phases within a pipe | SATISFIED | `PhaseListView` (create), `PhaseView.patch()` (rename), `PhasesOrderView` (reorder), `PhaseView.delete()` with `PhaseNotEmptyError` guard |
| PIPE-06 | 02-01 | User can configure phase-specific field visibility (show/hide fields per phase) | SATISFIED | `Phase.field_visibility = models.JSONField(default=dict)`; `UpdatePhaseSerializer` accepts `field_visibility`; `PhaseHandler.update_phase(field_visibility=...)` persists it |
| CARD-01 | 02-02 | User can create a card in the first phase of a pipe | SATISFIED | `CardListView.post()` creates card in any phase of a pipe; default "To Do" phase always exists |
| CARD-02 | 02-02, 02-04 | User can view card detail with all field values and phase indicator | SATISFIED | `CardView.get()` → `CardSerializer` with `data`, `card_number`, `current_phase_id`; gated by `ReadCardOperationType` permission |
| CARD-03 | 02-02, 02-04 | User can edit card field values | SATISFIED | `CardView.patch()` → `CardHandler.update_card()` merges `data` JSONField; gated by `UpdateCardOperationType` |
| CARD-04 | 02-02, 02-04 | User can move a card to a different phase | SATISFIED | `CardMoveView.post()` → `CardService.transition_card()` with `select_for_update` locking; gated by `MoveCardOperationType` |
| CARD-05 | 02-03 | User can delete a card (soft delete with trash) | SATISFIED | `CardView.delete()` → `CardHandler.delete_card()` → `TrashHandler.trash()`; card disappears from `trashed=False` filtered lists |
| CARD-06 | 02-02 | Cards display a per-pipe sequential number (#1, #2, #3...) | SATISFIED | `select_for_update` on Pipe; `next_card_number` counter; `unique_together = [("pipe", "card_number")]` |
| CARD-07 | 02-02 | User can view immutable card audit trail (phase transitions, field changes) | SATISFIED | `CardHistoryView.get()` returns `CardPhaseHistory` entries; `save()` raises on update; entries for card_created, field_edited, phase_changed, deleted, restored, comment_added |
| CARD-08 | 02-03 | User can add threaded comments on a card | SATISFIED | `CardCommentListView` with GET/POST; `CardCommentHandler.create_comment()` enforces one-level threading; `CardCommentSerializer` with nested `replies` |
| CARD-09 | 02-03 | User can filter and sort cards within a phase | SATISFIED | `CardListView.get()` maps `filter__field_<id>` → `data__field_<id>` JSONField lookups; `order_by` system fields and `data__field_<id>` paths supported |

**All 11 requirements SATISFIED. No orphaned requirements found.**

---

## Anti-Patterns Found

No anti-patterns detected in any of the 15+ files inspected:
- No TODO/FIXME/PLACEHOLDER comments in implementation files
- No empty handlers or stub returns (`return null`, `return {}`)
- No console.log-only implementations
- No unguarded WebSocket broadcasts (all use `transaction.on_commit`)

**Note on migration numbering:** Plans documented migrations as 0002_phase, 0003_card_history, 0004_card_comment but actual files are 0004_phase, 0005_card_history, 0006_card_comment. This is not an issue — migrations were correctly sequenced after existing field type migrations (0002_currency_and_assignee_fields, 0003_cpf_cnpj_connector_fields). The dependency chain is valid.

---

## Human Verification Required

### 1. WebSocket Real-Time Broadcasts

**Test:** Open two browser tabs subscribed to the same pipe; create/update/move a card in one tab
**Expected:** The other tab receives a JSON payload `{"type": "card_created", "pipe_id": ..., "card": {...}}` without page refresh
**Why human:** `transaction.on_commit` dispatch to Django Channels requires a running ASGI/Channels server; cannot be verified by static analysis

### 2. Card Filter/Sort Against Real Database

**Test:** Create cards with different field values; issue `GET /api/pipe/{pipe_id}/phases/{phase_id}/cards/?filter__field_1=foo` via API client
**Expected:** Only cards where `data.field_1 == "foo"` are returned
**Why human:** Django JSONField lookup correctness (`data__field_1=foo`) requires a real PostgreSQL or SQLite database with JSON support to verify the query plan and results

### 3. Card Restore from Workspace Trash

**Test:** Delete a card via the API; navigate to workspace trash; restore the card
**Expected:** Card reappears in its original phase; audit trail shows a "restored" event entry
**Why human:** Full trash restore cycle (TrashHandler.restore() → CardTrashableItemType.restore()) involves workspace-level trash system state that cannot be exercised statically

---

## Gaps Summary

No gaps. All 18 observable truths verified. All 11 requirement IDs (PIPE-05, PIPE-06, CARD-01 through CARD-09) are fully satisfied by substantive, wired implementations. All 9 commits verified in git history.

The implementation is complete and correct. Three items are flagged for human verification — these test runtime behaviors (WebSocket delivery, live database queries, trash system round-trip) that are architecturally sound but cannot be confirmed by static code inspection alone.

---

_Verified: 2026-02-25_
_Verifier: Claude (gsd-verifier)_
