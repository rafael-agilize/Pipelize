---
phase: 02-core-models
plan: 02
subsystem: api
tags: [django, baserow, card-model, audit-trail, select-for-update, rest-api, websocket, signals, migration]

# Dependency graph
requires:
  - "02-01: Phase model and Pipe.next_card_number counter"
provides:
  - "Card Django model with JSONField data, card_number, FractionOrderableMixin-compatible DecimalField order"
  - "CardPhaseHistory append-only audit trail model"
  - "CardHandler with create_card (select_for_update on Pipe), update_card, get_card, list_cards"
  - "CardService.transition_card with select_for_update on Card row"
  - "Card REST API: CardListView, CardView, CardMoveView, CardHistoryView"
  - "WebSocket signal receivers for card_created, card_updated, card_phase_changed (on_commit)"
  - "Migration 0003_card_history creating both tables with indexes"
affects:
  - "02-03: Trash integration (adds TrashableModelMixin to Card)"
  - "All subsequent plans that reference Card or CardPhaseHistory"

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "select_for_update(of=(\"self\",)) on Pipe for sequential card number assignment — prevents concurrent duplicate numbers"
    - "select_for_update(of=(\"self\",)) on Card for transition locking — prevents concurrent conflicting moves"
    - "Append-only model pattern: save() raises on update, delete() requires _cascade kwarg"
    - "JSONField merge pattern: card.data = {**card.data, **data} for partial field updates"
    - "Decimal(\"0.5\") as top-of-phase order — leaves room for fractional ordering (Phase 7 kanban)"
    - "WS broadcast pattern: transaction.on_commit(send_ws_message) for all card events"

key-files:
  created:
    - "backend/src/baserow/contrib/pipe/service.py"
    - "backend/src/baserow/contrib/pipe/api/cards/__init__.py"
    - "backend/src/baserow/contrib/pipe/api/cards/views.py"
    - "backend/src/baserow/contrib/pipe/api/cards/serializers.py"
    - "backend/src/baserow/contrib/pipe/api/cards/errors.py"
    - "backend/src/baserow/contrib/pipe/migrations/0003_card_history.py"
  modified:
    - "backend/src/baserow/contrib/pipe/models.py - added Card and CardPhaseHistory models"
    - "backend/src/baserow/contrib/pipe/signals.py - added card_created, card_updated, card_phase_changed"
    - "backend/src/baserow/contrib/pipe/exceptions.py - added CardNotFoundError, CardAlreadyInPhaseError"
    - "backend/src/baserow/contrib/pipe/handler.py - added CardHandler class"
    - "backend/src/baserow/contrib/pipe/api/urls.py - registered 4 card URL patterns"
    - "backend/src/baserow/contrib/pipe/ws/signals.py - added 3 card WS signal receivers"

key-decisions:
  - "on_delete=PROTECT on current_phase FK — DB-level safety net prevents phase deletion when cards exist"
  - "DecimalField order (max_digits=40, decimal_places=20) — FractionOrderableMixin compatibility for Phase 7 kanban"
  - "unique_together on (pipe, card_number) — DB-level guarantee against duplicate card numbers"
  - "CardPhaseHistory delete() requires _cascade kwarg — allows Django CASCADE while blocking direct deletion"
  - "Migration written manually — test settings block BASEROW_OSS_ONLY env var via os.getenv patch"
  - "errors.py created for cards API following phases pattern — map_exceptions requires error tuples"

# Metrics
duration: 5min
completed: 2026-02-25
---

# Phase 2 Plan 2: Card Model, CardHandler, CardService, and REST API Summary

**Card CRUD and transition API with race-condition-safe sequential numbering, immutable audit trail, and real-time WebSocket updates**

## Performance

- **Duration:** 5 min
- **Started:** 2026-02-25T23:32:35Z
- **Completed:** 2026-02-25T23:37:35Z
- **Tasks:** 2
- **Files modified:** 12

## Accomplishments

- `Card` model with `pipe` FK, `current_phase` FK (PROTECT), `card_number`, `data` JSONField, `created_by`, `order` (DecimalField for FractionOrderableMixin), `trashed` BooleanField
- Composite index on `(pipe, current_phase, order)` and `(pipe, card_number)`; `unique_together` on `(pipe, card_number)` for DB-level sequential number guarantee
- `CardPhaseHistory` append-only audit trail: `save()` raises `NotImplementedError` on update; `delete()` raises unless `_cascade=True` kwarg passed
- Card signals: `card_created`, `card_updated`, `card_phase_changed`
- Migration `0003_card_history` creates both tables with all indexes
- `CardHandler.create_card()` uses `select_for_update(of=("self",))` on `Pipe` row to prevent concurrent duplicate card number assignment
- `CardHandler.update_card()` merges JSONField data (partial update); creates `field_edited` audit entry
- `CardHandler.get_card()` and `list_cards()` filter `trashed=False`
- `CardService.transition_card()` uses `select_for_update(of=("self",))` on `Card` row; raises `CardAlreadyInPhaseError` if already in phase
- Card REST API: `CardListView` (GET/POST), `CardView` (GET/PATCH), `CardMoveView` (POST), `CardHistoryView` (GET)
- URL patterns registered at `/api/pipe/{pipe_id}/phases/{phase_id}/cards/`, `/api/pipe/cards/{card_id}/`
- WebSocket signal receivers for all three card events, all wrapped in `transaction.on_commit`

## Task Commits

Each task was committed atomically:

1. **Task 1: Card and CardPhaseHistory models with migration** - `4aa35965b` (feat)
2. **Task 2: CardHandler, CardService, Card REST API, and WebSocket signals** - `52be9b89d` (feat)

**Plan metadata:** `[pending]` (docs: complete plan)

## Files Created/Modified

- `backend/src/baserow/contrib/pipe/models.py` - Card and CardPhaseHistory models added
- `backend/src/baserow/contrib/pipe/signals.py` - card_created, card_updated, card_phase_changed signals
- `backend/src/baserow/contrib/pipe/exceptions.py` - CardNotFoundError, CardAlreadyInPhaseError added
- `backend/src/baserow/contrib/pipe/migrations/0003_card_history.py` - Creates pipe_card and pipe_cardphasehistory tables
- `backend/src/baserow/contrib/pipe/handler.py` - CardHandler class with create, update, get, list methods
- `backend/src/baserow/contrib/pipe/service.py` - CardService.transition_card with select_for_update
- `backend/src/baserow/contrib/pipe/api/cards/__init__.py` - Package init
- `backend/src/baserow/contrib/pipe/api/cards/serializers.py` - CardSerializer, CreateCardSerializer, UpdateCardSerializer, MoveCardSerializer, CardPhaseHistorySerializer
- `backend/src/baserow/contrib/pipe/api/cards/views.py` - CardListView, CardView, CardMoveView, CardHistoryView
- `backend/src/baserow/contrib/pipe/api/cards/errors.py` - ERROR_CARD_NOT_FOUND, ERROR_CARD_ALREADY_IN_PHASE
- `backend/src/baserow/contrib/pipe/api/urls.py` - 4 card URL patterns registered
- `backend/src/baserow/contrib/pipe/ws/signals.py` - WS receivers for card_created, card_updated, card_phase_changed

## Decisions Made

- `on_delete=PROTECT` on `current_phase` FK — database-level safety net; even if `delete_phase` check is bypassed the DB enforces the constraint
- `DecimalField(max_digits=40, decimal_places=20)` for order — matches `FractionOrderableMixin` contract for Phase 7 kanban drag-drop ordering
- `unique_together = [("pipe", "card_number")]` — DB-level uniqueness guarantee on top of the select_for_update counter approach
- `CardPhaseHistory.delete()` requires `_cascade=True` kwarg — preserves Django's CASCADE mechanism while blocking accidental direct deletion
- Migration written manually (not via `makemigrations`) — test settings patch `os.getenv` to block env vars like `BASEROW_OSS_ONLY`, making `makemigrations` fail due to missing premium/enterprise plugins
- Created `api/cards/errors.py` following the `api/phases/errors.py` pattern — required by `@map_exceptions` decorator

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical functionality] Created api/cards/errors.py**
- **Found during:** Task 2 — views needed `ERROR_CARD_NOT_FOUND` and `ERROR_CARD_ALREADY_IN_PHASE` constants
- **Issue:** Plan described views with `@map_exceptions` but did not explicitly list an errors.py file
- **Fix:** Created `api/cards/errors.py` following the phases pattern from `api/phases/errors.py`
- **Files modified:** `backend/src/baserow/contrib/pipe/api/cards/errors.py` (new file)
- **Commit:** 52be9b89d

**2. [Rule 3 - Blocking issue] Migration written manually instead of using makemigrations**
- **Found during:** Task 1 — `makemigrations` fails because test settings patch `os.getenv`, blocking `BASEROW_OSS_ONLY` env var, causing missing baserow_premium/enterprise imports
- **Issue:** The project's test settings use `with patch("os.getenv", getenv_for_tests)` which only allows DATABASE_* env vars, so the normal `BASEROW_OSS_ONLY=true` workaround doesn't work
- **Fix:** Wrote migration file manually following the exact patterns from `0002_phase.py`
- **Files modified:** `backend/src/baserow/contrib/pipe/migrations/0003_card_history.py`
- **Commit:** 4aa35965b

## Issues Encountered

None beyond the auto-fixed deviations above.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- Card model and CardHandler complete — Plan 02-03 (Trash integration) can add `TrashableModelMixin` to Card
- CardPhaseHistory audit trail ready — Plan 05 (Automations) can add `comment_added` event type entries
- WS infrastructure ready for card events — frontend clients subscribed to pipe group will receive real-time card updates
- `CardService.transition_card` select_for_update pattern established — Phase 5 automation triggers can safely call this without deadlocks

## Self-Check: PASSED
