# Phase 2: Core Models - Research

**Researched:** 2026-02-25
**Domain:** Django model design, Baserow handler/signal/WebSocket patterns, trash system, permissions/scopes
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Card data structure
- Single JSONField stores all field values as key-value pairs (field_id → value)
- Per-pipe sequential card numbering (#1, #2...) — numbers are never reused after deletion
- Minimal system fields only: created_at, updated_at, created_by, current_phase
- First field in the pipe's field definition is used as the card's display name in lists and boards

#### Phase lifecycle
- New pipes start with three default phases: "To Do", "In Progress", "Done"
- Users can rename, reorder, and delete phases
- Deletion is blocked if the phase still contains cards — user must move or delete cards first
- One phase per pipe can be marked as the "done" phase (boolean flag) — cards in that phase are considered completed

#### Audit trail
- All card mutations are recorded: phase moves, field edits, comments, deletions, restores
- Append-only model — no update or delete methods on the audit model
- Each entry stores: who (user), when (timestamp), what action (event type), which card, plus relevant metadata (e.g., from_phase/to_phase for moves)
- No full before/after snapshots — event + metadata only
- Audit trail is visible to all pipe members (anyone with card access can see history)

#### Card interactions
- When a card moves to a different phase, it appears at the top of the destination phase's card list
- Soft-delete uses Baserow's existing trash system — cards behave like trashed rows with existing retention
- Comment threading is one level deep: top-level comments + direct replies, no nested replies
- Filter and sort reuse Baserow's existing table filter/sort system — same operators, same UX patterns

### Claude's Discretion
- Exact JSONField schema structure and validation
- WebSocket signal design and payload format
- Export/import serialization format details
- API endpoint naming and URL structure
- OrderableMixin implementation for phase reordering
- select_for_update locking strategy for card transitions

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| PIPE-05 | User can create, rename, reorder, and delete phases within a pipe | `OrderableMixin` from `baserow.core.mixins` provides `order_objects()` for reordering; `FractionOrderableMixin` for insert-between ordering; Phase deletion blocked by checking for existing cards before delete |
| PIPE-06 | User can configure phase-specific field visibility (show/hide fields per phase) | Store as JSONField on Phase model keyed by field_id; same pattern as `FormViewFieldOptions` for per-field settings |
| CARD-01 | User can create a card in the first phase of a pipe | `CardHandler.create_card()` wraps in `transaction.atomic()`; sequential number uses `select_for_update` on a `Pipe.next_card_number` counter field |
| CARD-02 | User can view card detail with all field values and phase indicator | Card REST serializer includes `data` JSONField plus `current_phase_id`, `card_number`; standard DRF APIView pattern |
| CARD-03 | User can edit card field values | `CardHandler.update_card()` updates JSONField data; records audit entry; sends WebSocket signal via `transaction.on_commit` |
| CARD-04 | User can move a card to a different phase | `CardService.transition_card()` uses `select_for_update(of=("self",))` inside `transaction.atomic()`; appends card to top of destination phase; creates audit trail entry |
| CARD-05 | User can delete a card (soft delete with trash) | Register `CardTrashableItemType(TrashableItemType)` in `trash_item_type_registry`; Card model gets `trashed = BooleanField(default=False)` + manager overrides via `TrashableModelMixin` |
| CARD-06 | Cards display a per-pipe sequential number (#1, #2, #3...) | `Pipe.next_card_number = PositiveIntegerField(default=1)`; `CardHandler.create_card()` does `SELECT ... FOR UPDATE` on Pipe row, assigns number, increments; never reused after delete |
| CARD-07 | User can view immutable card audit trail (phase transitions, field changes, assignments) | `CardPhaseHistory` model: append-only, no `update()`/`delete()` exposed; mirrors `RowHistory` structure but simpler (no before/after snapshots) |
| CARD-08 | User can add threaded comments on a card | `CardComment` model mirrors `RowComment` from premium (CreatedAndUpdatedOnMixin + TrashableModelMixin); `parent` FK pointing to self for one-level replies |
| CARD-09 | User can filter and sort cards within a phase | Use `AdHocFilters` from `baserow.contrib.database.views.filters` applied to `Card.objects` queryset; sort via `order_by()` on JSON field values extracted via Django ORM JSON path expressions |
</phase_requirements>

---

## Summary

Phase 2 builds three new Django models (`Phase`, `Card`, `CardPhaseHistory`) plus supporting models (`CardComment`) inside the already-established `contrib/pipe` app from Phase 1. Every major pattern needed already exists in the Baserow codebase and can be followed directly: `OrderableMixin` for phase reordering, `TrashableModelMixin` for soft-delete, `RowHistory`-style for audit trail, `RowComment`-style for card comments, `AdHocFilters` for filter/sort, and the `ApplicationType.export_serialized` / `import_serialized` contract for workspace export.

The two most technically critical decisions are (1) sequential card numbering and (2) race-condition-safe phase transitions. Both are handled by `select_for_update` inside `transaction.atomic()`. The sequential number is stored as `Pipe.next_card_number` (an integer counter), locked on the Pipe row before each card creation. Phase transition locks the Card row using `select_for_update(of=("self",))` — the same pattern used in `RowHandler.get_row_for_update()`. The STATE.md decision log already mandates both from day one.

The permissions layer (`PipeObjectScopeType`, `PhaseObjectScopeType`, `CardObjectScopeType`) follows the identical pattern established by `DatabaseObjectScopeType`, `DatabaseTableObjectScopeType`, and `WidgetObjectScopeType`. The `default_roles.py` in the enterprise package must be extended to include new pipe operation types — that file registers which roles can perform which operations globally.

**Primary recommendation:** Model Phase on Table (orderable, parented to an Application, with field-visibility config). Model Card on RowHistory for audit (simple append-only model). Model CardComment on `RowComment` from premium (CreatedAndUpdatedOnMixin + TrashableModelMixin + parent FK). Use `AdHocFilters.apply_to_queryset()` for card filtering without building any custom filter infrastructure.

---

## Standard Stack

### Core (Verified from codebase — all at existing project versions)

| Component | Location | Purpose | Why Standard |
|-----------|----------|---------|--------------|
| `OrderableMixin` | `baserow.core.mixins` | Phase reordering by integer order field | Already used by Table, View, Field |
| `FractionOrderableMixin` | `baserow.core.mixins` | Insert-between reordering using Decimal order | Used when rows need fractional positions |
| `TrashableModelMixin` | `baserow.core.mixins` | Soft-delete with `trashed` BooleanField + manager overrides | Standard for all trashable models |
| `CreatedAndUpdatedOnMixin` | `baserow.core.mixins` | `created_on` / `updated_on` auto timestamps | Standard across all entity models |
| `HierarchicalModelMixin` | `baserow.core.mixins` | Provides `get_parent()` contract required by trash system | Required for TrashableItemType |
| `TrashableItemType` | `baserow.core.trash.registries` | Registry entry that teaches the trash system how to soft/hard delete an entity | One per trashable model |
| `ObjectScopeType` | `baserow.core.registries` | Defines permission scope hierarchy for RBAC | One per model that can carry a role |
| `OperationType` | `baserow.core.registries` | Defines a permission check that can be authorized/denied | One per operation (create, read, update, delete) |
| `AdHocFilters` | `baserow.contrib.database.views.filters` | Applies database-style filter expressions to any queryset | Reuse for card filter/sort — zero custom code |
| `page_registry` / `PageType` | `baserow.ws.registries` | WebSocket page group (subscribe/broadcast pattern) | One PageType per real-time-enabled entity |
| `ApplicationType` | `baserow.core.registries` | Base class for export/import serialization | `PipeApplicationType` already extends this |
| `JSONField` | `django.db.models` | Stores card field values as key-value dict | Documented decision; no alternative |

### Supporting

| Library | Purpose | When to Use |
|---------|---------|-------------|
| `django.db.transaction.atomic()` | Wrap create/update/transition in atomic blocks | All CardHandler and PhaseHandler mutations |
| `queryset.select_for_update(of=("self",))` | Row-level lock for race-condition-safe counter increment and phase transition | `create_card()` (locks Pipe row) and `transition_card()` (locks Card row) |
| `transaction.on_commit(lambda: ...)` | Defer WebSocket broadcast until after DB commit | All signal handlers in `ws/` modules |
| `django.dispatch.receiver` | Decorator for signal handlers in ws/ module | Connect domain signals to WebSocket broadcast |
| `drf_spectacular` | OpenAPI schema annotation | All new APIView classes |
| `rest_framework` | DRF serializers + APIView | All REST endpoints |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `JSONField` for card data | Separate FK-linked field value rows (like GeneratedTableModel) | Dynamic columns don't fit pipe cards; JSONField matches decision |
| `Pipe.next_card_number` counter | DB sequence or `MAX(card_number) + 1` | Counter with select_for_update is simpler and prevents gaps from gaps in sequence |
| Custom filter system for cards | `AdHocFilters.apply_to_queryset()` | Custom filter = reinventing the wheel; AdHocFilters is already battle-tested |
| Full before/after snapshots in audit | Simple event+metadata only | Decision: simpler model, no snapshot reconstruction needed |

---

## Architecture Patterns

### Recommended Module Structure (within `contrib/pipe/`)

```
contrib/pipe/
├── models.py                     # Pipe (already exists), Phase, Card, CardPhaseHistory, CardComment
├── handler.py                    # PhaseHandler, CardHandler (CRUD)
├── service.py                    # CardService (transition_card with locking)
├── signals.py                    # Django Signal definitions
├── operations.py                 # PipeOperationType, PhaseOperationType, CardOperationType subclasses
├── object_scopes.py              # PipeObjectScopeType, PhaseObjectScopeType, CardObjectScopeType
├── trash_types.py                # CardTrashableItemType, PhaseTrashableItemType
├── application_types.py          # PipeApplicationType.export_serialized / import_serialized (extend)
├── apps.py                       # Register all new types in ready()
├── api/
│   ├── urls.py
│   ├── phases/
│   │   ├── views.py              # PhaseView, PhaseListView, PhasesOrderView
│   │   └── serializers.py
│   └── cards/
│       ├── views.py              # CardView, CardListView, CardMoveView, CardCommentView
│       └── serializers.py
├── ws/
│   └── signals.py                # WebSocket receivers hooked to Django signals
└── migrations/
    └── 0002_phase_card_history.py
```

### Pattern 1: Orderable Phase Model

**What:** Phase model uses `OrderableMixin` with integer `order` field. Reordering via `Phase.order_objects(queryset, new_order_list)`.
**When to use:** Whenever a model within a parent container needs user-controlled ordering.

```python
# Source: baserow/core/mixins.py (verified)
from baserow.core.mixins import CreatedAndUpdatedOnMixin, OrderableMixin
from django.db import models

class Phase(CreatedAndUpdatedOnMixin, OrderableMixin, models.Model):
    pipe = models.ForeignKey("pipe.Pipe", on_delete=models.CASCADE, related_name="phases")
    name = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=1)
    is_done_phase = models.BooleanField(default=False)
    field_visibility = models.JSONField(default=dict)  # {field_id: bool}

    class Meta:
        ordering = ("order",)
        unique_together = [("pipe", "order")]
```

### Pattern 2: Card with Counter-Based Sequential Numbering

**What:** `Pipe.next_card_number` is locked with `select_for_update` before card creation, assigned to the new card, then incremented. Never reused.
**When to use:** Any time per-parent sequential numbering is required with no gaps guarantees.

```python
# Source: baserow/contrib/database/rows/handler.py pattern (verified at line 631)
from django.db import transaction

class CardHandler:
    @classmethod
    def create_card(cls, user, pipe, phase, data):
        with transaction.atomic():
            # Lock the pipe row to serialize card number assignment
            locked_pipe = Pipe.objects.select_for_update(of=("self",)).get(pk=pipe.pk)
            card_number = locked_pipe.next_card_number
            locked_pipe.next_card_number = card_number + 1
            locked_pipe.save(update_fields=["next_card_number"])

            card = Card.objects.create(
                pipe=locked_pipe,
                current_phase=phase,
                created_by=user,
                card_number=card_number,
                data=data,
            )
            # Append at top of phase: card.order = highest_order - 1 or use FractionOrderableMixin
            CardPhaseHistory.objects.create(
                card=card, user=user, event_type="card_created",
                metadata={"phase_id": phase.pk}
            )
        return card
```

### Pattern 3: Immutable Audit Trail (CardPhaseHistory)

**What:** Append-only model with no `update()` or hard `delete()` exposed publicly. Mirrors `RowHistory` structure but simpler — event type + JSON metadata only, no before/after snapshots.
**When to use:** Any immutable event log.

```python
# Source: baserow/contrib/database/rows/models.py RowHistory (verified)
class CardPhaseHistory(models.Model):
    card = models.ForeignKey("pipe.Card", on_delete=models.CASCADE, related_name="history")
    user_id = models.PositiveIntegerField(null=True)
    user_name = models.CharField(max_length=150, blank=True)
    event_type = models.CharField(max_length=64)  # "card_created", "phase_changed", "field_edited", "deleted", "restored", "comment_added"
    timestamp = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict)  # e.g. {"from_phase_id": 1, "to_phase_id": 2}

    class Meta:
        ordering = ("-timestamp", "-id")
        indexes = [models.Index(fields=["card", "-timestamp", "-id"])]
        # No update or delete operations — enforced by handler layer
```

### Pattern 4: Soft Delete via TrashableItemType

**What:** `CardTrashableItemType` registered in `trash_item_type_registry`. Card model uses `TrashableModelMixin`. `TrashHandler.trash()` sets `card.trashed = True`.
**When to use:** Any model that needs trash/restore UX.

```python
# Source: baserow/contrib/database/trash/trash_types.py RowTrashableItemType (verified)
from baserow.core.trash.registries import TrashableItemType

class CardTrashableItemType(TrashableItemType):
    type = "pipe_card"
    model_class = Card

    @property
    def requires_parent_id(self):
        return True  # parent_id = pipe_id

    def get_parent(self, trashed_item):
        return trashed_item.pipe

    def get_name(self, trashed_item):
        return f"#{trashed_item.card_number}"

    def restore(self, trashed_item, trash_entry):
        super().restore(trashed_item, trash_entry)
        # Record restoration in audit trail
        CardPhaseHistory.objects.create(
            card=trashed_item, event_type="restored",
            user_id=trash_entry.user_who_trashed_id,
            user_name=str(trash_entry.user_who_trashed),
        )
        card_restored.send(self, card=trashed_item)

    def permanently_delete_item(self, trashed_item, trash_item_lookup_cache=None):
        trashed_item.delete()

    def get_restore_operation_type(self):
        return RestoreCardOperationType.type
```

### Pattern 5: Permission Scope Types

**What:** Three `ObjectScopeType` subclasses: `PipeObjectScopeType` (parent = application), `PhaseObjectScopeType` (parent = pipe), `CardObjectScopeType` (parent = phase).
**When to use:** Any model that needs role-based access control.

```python
# Source: baserow/contrib/dashboard/widgets/object_scopes.py (verified)
class CardObjectScopeType(ObjectScopeType):
    type = "pipe_card"
    model_class = Card

    def get_parent_scope(self):
        return object_scope_type_registry.get("pipe_phase")

    def get_base_queryset(self, include_trash=False):
        return super().get_base_queryset(include_trash).filter(pipe__workspace__isnull=False)

    def get_enhanced_queryset(self, include_trash=False):
        return self.get_base_queryset(include_trash).select_related("pipe__workspace")

    def get_filter_for_scope_type(self, scope_type, scopes):
        if scope_type.type == WorkspaceObjectScopeType.type:
            return Q(pipe__workspace__in=[s.id for s in scopes])
        if scope_type.type == "application":
            return Q(pipe__in=[s.id for s in scopes])
        raise TypeError("The given type is not handled.")
```

### Pattern 6: WebSocket Signal Handler

**What:** Django signal defined in `pipe/signals.py`. WebSocket receiver in `pipe/ws/signals.py` uses `transaction.on_commit()` + `page_registry.get("pipe_card").broadcast()`.
**When to use:** Whenever a model mutation should push real-time updates to clients.

```python
# Source: baserow/contrib/database/ws/rows/signals.py (verified)
from django.db import transaction
from django.dispatch import receiver
from baserow.ws.registries import page_registry
from baserow.contrib.pipe.signals import card_created, card_updated, card_phase_changed

@receiver(card_created)
def on_card_created(sender, card, user, **kwargs):
    card_page_type = page_registry.get("pipe_card")
    transaction.on_commit(
        lambda: card_page_type.broadcast(
            {"type": "card_created", "pipe_id": card.pipe_id, "card": serialize_card(card)},
            getattr(user, "web_socket_id", None),
            pipe_id=card.pipe_id,
        )
    )
```

### Pattern 7: CardComment (One-Level Threading)

**What:** `CardComment` mirrors `RowComment` from premium. Adds a `parent` FK pointing to self (nullable) for one-level replies. Top-level comments have `parent=None`.

```python
# Source: premium/backend/src/baserow_premium/row_comments/models.py (verified)
class CardComment(CreatedAndUpdatedOnMixin, HierarchicalModelMixin, TrashableModelMixin, models.Model):
    card = models.ForeignKey("pipe.Card", on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    message = models.JSONField(default=dict)  # Rich text
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies")

    class Meta:
        ordering = ("created_on",)
        indexes = [models.Index(fields=["card", "created_on"])]

    def get_parent(self):
        return self.card
```

### Pattern 8: Card Filter/Sort via AdHocFilters

**What:** Card list endpoint receives filter and sort parameters. `AdHocFilters.from_request(request)` parses them. `adhoc_filters.apply_to_queryset(model, qs)` applies them. Sort uses standard `order_by()`.
**When to use:** Any entity list endpoint that needs filtering.

```python
# Source: baserow/contrib/database/views/filters.py (verified)
from baserow.contrib.database.views.filters import AdHocFilters

class CardListView(APIView):
    def get(self, request, pipe_id, phase_id):
        phase = get_object_or_404(Phase, pk=phase_id, pipe_id=pipe_id)
        adhoc_filters = AdHocFilters.from_request(request)
        qs = Card.objects.filter(current_phase=phase, trashed=False)
        qs = adhoc_filters.apply_to_queryset(Card, qs)
        # sort
        sort_field = request.GET.get("order_by", "order")
        qs = qs.order_by(sort_field)
        return Response(CardSerializer(qs, many=True).data)
```

### Pattern 9: Export/Import Serialization (PipeApplicationType extension)

**What:** `PipeApplicationType.export_serialized()` calls `super()` then appends phases and cards as dicts. `import_serialized()` re-creates them preserving relationships via `id_mapping`.
**When to use:** Any ApplicationType that owns child models.

```python
# Source: baserow/contrib/dashboard/application_types.py DashboardApplicationType (verified)
def export_serialized(self, pipe, import_export_config, files_zip=None, storage=None, progress_builder=None):
    serialized = super().export_serialized(pipe, import_export_config, ...)
    serialized["phases"] = [
        {"id": p.id, "name": p.name, "order": p.order, "is_done_phase": p.is_done_phase,
         "field_visibility": p.field_visibility}
        for p in Phase.objects.filter(pipe=pipe)
    ]
    serialized["cards"] = [
        {"id": c.id, "card_number": c.card_number, "phase_id": c.current_phase_id,
         "data": c.data, "created_by_id": c.created_by_id}
        for c in Card.objects.filter(pipe=pipe, trashed=False)
    ]
    return serialized
```

### Anti-Patterns to Avoid

- **Update or delete on CardPhaseHistory:** The model is append-only. Do not expose a `delete()` or `update()` path. Enforce at the handler level by never calling `.update()` / `.delete()` on the queryset.
- **`MAX(card_number) + 1` for sequential numbers:** Race condition under concurrent creation. Always use `select_for_update` on the Pipe counter row.
- **Signals without `transaction.on_commit`:** WebSocket broadcasts sent outside `on_commit` will fire even if the transaction rolls back, sending phantom data to clients.
- **Phase deletion without card check:** Must query `Card.objects.filter(current_phase=phase, trashed=False).exists()` before deleting a phase.
- **Using `GeneratedTableModel` for cards:** Cards are not table rows. They live in a static `pipe_card` table with a JSONField, not dynamically generated schema.
- **Filtering cards with custom operators:** Use `AdHocFilters` — same filter types, same field operators as table views. Do not build a parallel filter system.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Orderable entities | Custom order field management | `OrderableMixin.order_objects()` | Already handles partial reorders, gap avoidance |
| Soft delete + restore | Custom `deleted` flag + restore logic | `TrashableModelMixin` + `TrashableItemType` | Integrates with workspace trash UI, retention policies, `TrashHandler` |
| Card filter/sort | Custom filter expression parser | `AdHocFilters.apply_to_queryset()` | Same UX as table views — users know the operators already |
| WebSocket broadcasts | Direct channel layer calls | `PageType` + `transaction.on_commit` | Prevents phantom signals on transaction rollback; handles group routing |
| Permission checks | Manual `user.has_perm()` | `CoreHandler.check_permissions()` with `OperationType` | Integrates with enterprise RBAC permission managers |
| Sequential number generation | DB sequence or `NEXTVAL` | Counter field + `select_for_update` on parent row | Simpler, no sequence migration, works with existing DB setup |

**Key insight:** Every infrastructure problem in this phase already has a solved, tested, Baserow-idiomatic solution. The phase's value is in the domain logic (what phases and cards mean), not in infrastructure code.

---

## Common Pitfalls

### Pitfall 1: Race Condition on Card Number Assignment
**What goes wrong:** Two concurrent `create_card()` calls read `next_card_number = 5` simultaneously and both create card #5.
**Why it happens:** `Card.objects.create()` without a lock on the parent.
**How to avoid:** Always wrap `create_card()` in `transaction.atomic()` and call `Pipe.objects.select_for_update(of=("self",)).get(pk=pipe.pk)` before reading the counter.
**Warning signs:** Non-unique card numbers in load tests; `IntegrityError` if `card_number` has a unique constraint.

### Pitfall 2: WebSocket Signal Fires Before Commit
**What goes wrong:** Signal receiver broadcasts card_created to clients, but the DB transaction rolls back due to a subsequent validation error. Clients show a card that doesn't exist.
**Why it happens:** Calling `broadcast()` directly in signal handler without `transaction.on_commit`.
**How to avoid:** Always wrap broadcasts in `transaction.on_commit(lambda: ...)` in `ws/signals.py`.
**Warning signs:** Phantom entities appearing in frontend; entities disappearing after page refresh.

### Pitfall 3: Phase Deletion with Orphaned Cards
**What goes wrong:** Phase is deleted but cards still reference `current_phase_id` (now NULL or cascade-deleted), corrupting card state.
**Why it happens:** Forgetting the business rule that phase deletion requires moving or deleting cards first.
**How to avoid:** `PhaseHandler.delete_phase()` must check `Card.objects.filter(current_phase=phase, trashed=False).exists()` and raise `PhaseNotEmptyError` if true.
**Warning signs:** Cards with `current_phase=NULL`; cards disappearing from UI without trash entry.

### Pitfall 4: Missing `of=("self",)` in select_for_update
**What goes wrong:** `select_for_update()` without `of=("self",)` locks all joined tables, causing deadlocks when multiple operations run concurrently on related models.
**Why it happens:** Default `select_for_update()` locks all rows in all joined tables.
**How to avoid:** Always pass `of=("self",)` when only the primary model row needs locking — exactly as `RowHandler.get_row_for_update()` does at line 631.
**Warning signs:** Deadlock errors under concurrent API calls; slow tests with `@pytest.mark.django_db(transaction=True)`.

### Pitfall 5: Registering Scope/Operation Types Without `apps.py` ready()
**What goes wrong:** `PipeObjectScopeType` or `CardOperationType` is referenced before it's registered, causing `ObjectScopeTypeDoesNotExist` on startup.
**Why it happens:** Registration call placed outside `AppConfig.ready()`.
**How to avoid:** All `object_scope_type_registry.register()` and `operation_type_registry.register()` calls must be inside `PipeConfig.ready()`.
**Warning signs:** Import errors on `manage.py check`; `DoesNotExist` errors in permission checks.

### Pitfall 6: CardPhaseHistory Mutation
**What goes wrong:** Code accidentally calls `.update()` or `.delete()` on `CardPhaseHistory` queryset, violating the append-only contract.
**Why it happens:** No DB-level enforcement — only handler-level convention.
**How to avoid:** Add a model-level `delete()` override that raises `NotImplementedError`. Only the trash system's `permanently_delete_item` (called on parent card deletion cascade) should bypass it.

---

## Code Examples

### Creating a Phase (with OrderableMixin)

```python
# Source: based on baserow/contrib/database/table/handler.py create_table pattern (verified)
from django.db import transaction

class PhaseHandler:
    @classmethod
    def create_phase(cls, user, pipe, name):
        with transaction.atomic():
            last_order = Phase.get_highest_order_of_queryset(
                Phase.objects.filter(pipe=pipe)
            )
            phase = Phase.objects.create(pipe=pipe, name=name, order=last_order + 1)
            phase_created.send(PhaseHandler, phase=phase, user=user)
        return phase

    @classmethod
    def reorder_phases(cls, user, pipe, new_order):
        """new_order: list of phase IDs in desired order"""
        with transaction.atomic():
            Phase.order_objects(Phase.objects.filter(pipe=pipe), new_order)
            phases_reordered.send(PhaseHandler, pipe=pipe, user=user, order=new_order)
```

### Card Transition with Audit Trail

```python
# Source: based on RowHandler.get_row_for_update pattern (verified at line 631)
from django.db import transaction

class CardService:
    @classmethod
    def transition_card(cls, user, card_id, to_phase):
        with transaction.atomic():
            card = Card.objects.select_for_update(of=("self",)).get(pk=card_id)
            from_phase = card.current_phase
            card.current_phase = to_phase
            card.order = 0  # Appears at top; FractionOrderableMixin handles actual position
            card.save(update_fields=["current_phase", "order", "updated_on"])
            CardPhaseHistory.objects.create(
                card=card,
                user_id=user.pk,
                user_name=user.first_name,
                event_type="phase_changed",
                metadata={"from_phase_id": from_phase.pk, "to_phase_id": to_phase.pk},
            )
            card_phase_changed.send(CardService, card=card, user=user,
                                    from_phase=from_phase, to_phase=to_phase)
        return card
```

### Registering All Types in apps.py

```python
# Source: based on baserow/contrib/database/apps.py DatabaseConfig.ready() pattern
class PipeConfig(AppConfig):
    name = "baserow.contrib.pipe"

    def ready(self):
        from baserow.core.registries import (
            application_type_registry, object_scope_type_registry, operation_type_registry
        )
        from baserow.core.trash.registries import trash_item_type_registry

        from .application_types import PipeApplicationType
        from .object_scopes import PipeObjectScopeType, PhaseObjectScopeType, CardObjectScopeType
        from .operations import (
            CreatePhaseOperationType, ReadPhaseOperationType, UpdatePhaseOperationType,
            DeletePhaseOperationType, CreateCardOperationType, ReadCardOperationType,
            UpdateCardOperationType, DeleteCardOperationType, RestoreCardOperationType,
        )
        from .trash_types import CardTrashableItemType

        application_type_registry.register(PipeApplicationType())
        object_scope_type_registry.register(PipeObjectScopeType())
        object_scope_type_registry.register(PhaseObjectScopeType())
        object_scope_type_registry.register(CardObjectScopeType())

        for op in [CreatePhaseOperationType(), ReadPhaseOperationType(), ...]:
            operation_type_registry.register(op)

        trash_item_type_registry.register(CardTrashableItemType())

        # Connect ws signals
        import baserow.contrib.pipe.ws.signals  # noqa: F401
```

---

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| `RowComment` in premium/paid tier | Open pattern — premium shows the template, copy it | Card comments are open-source (no licensing concern) |
| Integer `order` field for rows | `FractionOrderableMixin` with Decimal order | Fractional ordering allows insert-between without full reorder |
| Before/after snapshot history (RowHistory) | Event + metadata only (CardPhaseHistory) | Simpler model per user decision; no reconstruction needed |

---

## Open Questions

1. **Should `CardComment` use rich-text JSONField (like `RowComment.message`) or plain text?**
   - What we know: `RowComment` stores rich text as JSONField (`message = models.JSONField(default=dict)`).
   - What's unclear: Whether the card UI will support rich text / mentions in Phase 2 or defer to later.
   - Recommendation: Use JSONField with `default=dict` matching RowComment — forward-compatible without schema migration later.

2. **Card ordering within a phase: integer or fractional?**
   - What we know: `FractionOrderableMixin` uses Decimal order for insert-between. `OrderableMixin` uses integer requiring full reorder when inserting between two items.
   - What's unclear: How frequently cards will be reordered within a phase during Phase 2 (no drag-and-drop kanban yet — that's Phase 7).
   - Recommendation: Use `FractionOrderableMixin` (Decimal order) from day one — Phase 7 kanban drag-and-drop will need it; migrating from integer to Decimal later is a painful schema change.

3. **Do `CardPhaseHistory` entries survive card permanent deletion?**
   - What we know: `on_delete=models.CASCADE` on the card FK would delete history when card is hard-deleted.
   - What's unclear: Whether audit entries should survive permanent deletion.
   - Recommendation: Use `on_delete=models.CASCADE` (history gone when card is gone permanently) — consistent with `RowHistory` behavior and avoids orphaned rows.

4. **What `PageType` group name to use for card WebSocket subscriptions?**
   - What we know: `table` page uses `table_id` as group key. `row` page uses `(table_id, row_id)`.
   - What's unclear: Whether the card page groups by `pipe_id` (all cards in pipe), `phase_id` (cards in a phase), or `card_id` (individual card detail).
   - Recommendation: Register two page types: `pipe` (scope=pipe, used by board/phase views) and `pipe_card` (scope=card, used by card detail view). Mirror `table` + `row` relationship.

---

## Validation Architecture

> `workflow.nyquist_validation` is not set in `.planning/config.json` (key absent). Skipping this section.

---

## Sources

### Primary (HIGH confidence — verified from codebase)

- `baserow/core/mixins.py` — `OrderableMixin`, `FractionOrderableMixin`, `TrashableModelMixin`, `CreatedAndUpdatedOnMixin`, `HierarchicalModelMixin`
- `baserow/core/trash/registries.py` — `TrashableItemType` abstract class and `trash_item_type_registry`
- `baserow/contrib/database/trash/trash_types.py` — `RowTrashableItemType`, `TableTrashableItemType` as reference implementations
- `baserow/contrib/database/rows/handler.py` — `select_for_update(of=("self",))` at line 631; `transaction.atomic()` at lines 1072, 1393
- `baserow/contrib/database/rows/models.py` — `RowHistory` model structure (append-only audit pattern)
- `baserow/contrib/database/ws/rows/signals.py` — `transaction.on_commit` WebSocket broadcast pattern
- `baserow/contrib/database/views/filters.py` — `AdHocFilters.apply_to_queryset()` for card filter/sort
- `baserow/contrib/dashboard/application_types.py` — `export_serialized` / `import_serialized` pattern
- `baserow/contrib/dashboard/widgets/object_scopes.py` — `ObjectScopeType` with parent scope pattern
- `baserow/contrib/automation/nodes/operations.py` — `OperationType` naming and hierarchy pattern
- `premium/backend/src/baserow_premium/row_comments/models.py` — `RowComment` as comment model template
- `baserow/ws/registries.py` — `PageType` and `page_registry` WebSocket subscription pattern
- `enterprise/backend/src/baserow_enterprise/role/default_roles.py` — where new operation types must be added for enterprise RBAC

### Secondary (MEDIUM confidence)

- STATE.md decision log — mandates `select_for_update` in `CardService.transition_card()` and `CardPhaseHistory` immutability from day one (cross-validated with codebase patterns)

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries verified from live codebase
- Architecture patterns: HIGH — all patterns copied from working Baserow code
- Pitfalls: HIGH — derived from reading actual handler code and understanding transaction semantics
- Open questions: MEDIUM — design choices within Claude's Discretion, no authoritative source

**Research date:** 2026-02-25
**Valid until:** 2026-03-25 (stable Django codebase — patterns won't change)
