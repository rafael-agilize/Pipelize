---
phase: 02-core-models
plan: 03
subsystem: api
tags: [django, rest-api, websocket, trash, comments, soft-delete, jsonfield]

# Dependency graph
requires:
  - phase: 02-02
    provides: Card model, CardHandler, CardPhaseHistory audit trail, Card REST API

provides:
  - CardComment model with one-level threading (parent FK to self)
  - CardTrashableItemType registered in Baserow trash system
  - CardHandler.delete_card() using TrashHandler.trash() for soft-delete
  - CardCommentHandler with create/list operations and threading enforcement
  - Comment REST API (GET/POST /api/pipe/cards/<id>/comments/)
  - Card DELETE endpoint with trash integration
  - Card list filter/sort via JSONField lookups (filter__field_<id>=value)
  - WebSocket signals for card_deleted, card_restored, comment_created events

affects:
  - 03-sla-rules (card lifecycle completeness)
  - 04-automations (comment and delete events as triggers)
  - 05-frontend (comment UI, card delete/restore, filter/sort controls)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - JSONField filter lookups pattern (filter__field_<id> -> data__field_<id>)
    - TrashableItemType registration pattern for custom models
    - One-level threading enforcement via parent.parent_id validation

key-files:
  created:
    - backend/src/baserow/contrib/pipe/trash_types.py
    - backend/src/baserow/contrib/pipe/migrations/0004_card_comment.py
  modified:
    - backend/src/baserow/contrib/pipe/models.py
    - backend/src/baserow/contrib/pipe/handler.py
    - backend/src/baserow/contrib/pipe/signals.py
    - backend/src/baserow/contrib/pipe/apps.py
    - backend/src/baserow/contrib/pipe/exceptions.py
    - backend/src/baserow/contrib/pipe/api/cards/views.py
    - backend/src/baserow/contrib/pipe/api/cards/serializers.py
    - backend/src/baserow/contrib/pipe/api/cards/errors.py
    - backend/src/baserow/contrib/pipe/api/urls.py
    - backend/src/baserow/contrib/pipe/ws/signals.py

key-decisions:
  - "AdHocFilters not used for card filtering — requires GeneratedTableModel columns; Django JSONField lookups (data__field_<id>) are used instead, mapping filter__field_<id> query params"
  - "CardTrashableItemType.restore() creates audit trail entry before sending card_restored signal — audit trail is always consistent even if signal fails"
  - "One-level threading enforced at handler level (NestedReplyNotAllowedError) not DB level — DB would need complex check constraint"
  - "card_deleted WS signal captures pipe_id and card_id before transaction commit to avoid accessing stale/trashed object after commit"

patterns-established:
  - "JSONField filter pattern: filter__field_<id>=value maps to data__field_<id>=value for Card.data JSONField queries"
  - "Trash integration pattern: CardHandler.delete_card() creates audit entry before calling TrashHandler.trash() — audit always records before soft-delete"
  - "Comment threading: top-level has parent=None, replies have parent pointing to top-level; handler validates parent.parent_id is None"

requirements-completed: [CARD-05, CARD-08, CARD-09]

# Metrics
duration: 12min
completed: 2026-02-25
---

# Phase 2 Plan 3: Card Comments, Trash Integration, and Filter/Sort Summary

**CardComment model with one-level threading, trash-integrated soft-delete via TrashHandler, and JSONField-based card filter/sort on the card list endpoint**

## Performance

- **Duration:** 12 min
- **Started:** 2026-02-25T23:45:00Z
- **Completed:** 2026-02-25T23:57:00Z
- **Tasks:** 2
- **Files modified:** 11

## Accomplishments

- CardComment model with JSONField message, parent FK for one-level threading, and TrashableModelMixin for soft-delete
- CardTrashableItemType registered in Baserow's trash_item_type_registry — cards can be soft-deleted and restored from workspace trash
- CardHandler.delete_card() uses TrashHandler.trash() for proper trash entry creation; card restore creates audit trail entry via CardTrashableItemType.restore()
- CardCommentHandler enforces one-level threading at handler level (NestedReplyNotAllowedError when parent.parent_id is not None)
- Card list endpoint supports JSONField filter/sort: filter__field_<id>=value, filter__field_<id>__contains=value, order_by=field or data__field_<id>
- WebSocket signals for card_deleted, card_restored, and comment_created broadcast to pipe group

## Task Commits

Each task was committed atomically:

1. **Task 1: CardComment model, CardTrashableItemType, and migration** - `ba0ed2173` (feat)
2. **Task 2: Comment API, card filter/sort, and card delete endpoint** - `ea103e963` (feat)

**Plan metadata:** (created in this step)

## Files Created/Modified

- `backend/src/baserow/contrib/pipe/models.py` - Added CardComment model with TrashableModelMixin, card FK, user FK, message JSONField, parent FK
- `backend/src/baserow/contrib/pipe/trash_types.py` - New: CardTrashableItemType for trash system integration
- `backend/src/baserow/contrib/pipe/migrations/0004_card_comment.py` - New: CardComment table and index migration
- `backend/src/baserow/contrib/pipe/signals.py` - Added card_deleted, card_restored, comment_created signals
- `backend/src/baserow/contrib/pipe/apps.py` - Register CardTrashableItemType in ready()
- `backend/src/baserow/contrib/pipe/handler.py` - Added CardHandler.delete_card() and CardCommentHandler class
- `backend/src/baserow/contrib/pipe/exceptions.py` - Added NestedReplyNotAllowedError, CommentNotFoundError
- `backend/src/baserow/contrib/pipe/api/cards/serializers.py` - Added CardCommentSerializer, CardCommentReplySerializer, CreateCommentSerializer
- `backend/src/baserow/contrib/pipe/api/cards/views.py` - Added CardCommentListView, card DELETE, card filter/sort in CardListView
- `backend/src/baserow/contrib/pipe/api/cards/errors.py` - Added ERROR_COMMENT_NOT_FOUND, ERROR_NESTED_REPLY_NOT_ALLOWED
- `backend/src/baserow/contrib/pipe/api/urls.py` - Added card_comments URL
- `backend/src/baserow/contrib/pipe/ws/signals.py` - Added WS receivers for card_deleted, card_restored, comment_created

## Decisions Made

- AdHocFilters is not used for card filtering — it requires GeneratedTableModel with real database columns. Card uses a single JSONField (`data`), so Django's native JSONField lookups (`data__field_<id>`) are used directly. Query params use the prefix `filter__field_<id>` which are translated to `data__field_<id>`.
- One-level threading is enforced in the handler, not at the DB level. A DB-level constraint would require complex check constraints. Handler enforcement provides clear error messages (NestedReplyNotAllowedError).
- card_deleted WebSocket handler captures pipe_id and card_id before the on_commit callback executes — avoids accessing the trashed object after commit.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Card full lifecycle is complete: create, update, move, delete (trash), restore, comment
- All card interactions create audit trail entries
- WebSocket signals broadcast all card events to pipe subscribers
- Ready for Phase 3: SLA and rules — card deletion/restoration events and audit trail entries are in place

---
*Phase: 02-core-models*
*Completed: 2026-02-25*
