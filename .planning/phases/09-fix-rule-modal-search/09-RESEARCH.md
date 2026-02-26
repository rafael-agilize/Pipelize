# Phase 9: Fix Rule Modal & Search - Research

**Researched:** 2026-02-26
**Domain:** Frontend/backend integration — rule violation modal data flow, kanban search field key resolution
**Confidence:** HIGH (all findings from direct codebase inspection, no external library research needed)

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Rule modal interaction:**
- Inline editing in the modal — each required field renders its editor directly in the modal
- Only show fields that are required AND currently empty — not all required fields
- After filling fields, user clicks a "Move card" confirm button (not auto-move)
- If user cancels the modal, any field values already entered are saved to the card (partial save)
- Modal remembers the intended target phase — after clicking Move, card goes to the correct column automatically

**Search behavior:**
- Real-time filtering with debounce (300ms) as user types
- Search matches against card title AND text-type field values (not just title)
- Case-insensitive contains matching ("mar" matches "Marketing", "March report")
- Non-matching cards are hidden entirely — phases with no matches show empty columns

**Validation feedback:**
- Field-level specific messages — "Fill in: Valor do contrato, Responsavel" naming each missing field
- Inline validation per field — red highlight/message below each empty required field
- Validation triggers on blur (when user leaves a field)
- "Move card" button is disabled (greyed out) until all required fields have valid values

**Drag-and-drop UX:**
- On blocked drag: card snaps back to original position + rule violation modal opens immediately
- After successful move from modal: card animates smoothly to the target column
- Drop zone hints: when dragging over a column with rules, show a subtle visual indicator (icon or border color) that rules will apply

### Claude's Discretion
- Exact animation timing and easing
- Drop zone indicator design (icon choice, color)
- Loading state while move is processing
- Modal layout and spacing

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| RULE-02 | System blocks card movement to next phase if required fields are empty | Backend `PhaseRuleViolationError` is thrown and caught. The blocking works. The modal fails to display fields due to key name mismatch in frontend error handling. Fix is in `PipeKanbanBoard.vue`. |
| RULE-03 | User sees clear validation errors when attempting blocked transitions | `RuleFillModal.vue` exists and renders fields, but receives empty `missingFields` array because the frontend reads `missing_fields` while backend sends `failed_rules`. Fix is renaming the key read site in `PipeKanbanBoard.vue`. |
| VIEW-02 | Drag-and-drop card movement between phases (enforces phase rules) | Drag-and-drop is fully implemented. The enforcement path works (backend raises, frontend catches). Integration gap is the response key name mismatch. |
| VIEW-05 | Kanban view supports filtering and sorting cards | Sorting works. Search is wired but broken because backend searches `data__title__icontains` (literal `"title"` key) while cards store values under numeric-string field IDs (e.g., `"42"`). Fix requires making search resolve through field definitions. |
</phase_requirements>

---

## Summary

Phase 9 closes two distinct integration gaps found during the v1.0 audit. Both bugs are already partially implemented — the infrastructure exists on both frontend and backend — but the data contracts between them are mismatched. No new features, no new models, no migrations. All work is in existing files.

**Bug 1: Rule modal receives empty field list.** When a drag is blocked by a phase rule, `PipeKanbanBoard.onMouseUp` catches the `ERROR_PHASE_RULE_VIOLATION` error and reads `error?.response?.data?.missing_fields`. But the backend `CardMoveView` returns `failed_rules` (not `missing_fields`). The `RuleFillModal` is correctly implemented and will work as soon as it receives a populated `missingFields` prop. The fix is a one-line key rename in `PipeKanbanBoard.vue`.

**Bug 2: Search returns no results.** `KanbanFilterBar` dispatches `applyFilters` with `filters.search`, which flows through the store and reaches `KanbanService.fetchBoard` as `?search=foo`. The backend reads `request.GET.get("search")` and applies `data__title__icontains=search`. The problem: card data is stored with numeric-string field IDs as keys (`{"42": "My Title"}`), not with `"title"` as a key. So `data__title__icontains` never matches anything. The search must be rewritten to look up the first field's ID (the "title field") from the `fields` list and filter by the correct key (e.g., `data__42__icontains`), or alternatively use a multi-field OR query across all text fields.

The decisions in CONTEXT.md expand scope slightly: search must match "card title AND text-type field values", blur-triggered validation, partial save on cancel, and drop zone hints. These require careful implementation beyond the one-line fix, but the architecture already supports them.

**Primary recommendation:** Fix the `failed_rules` key name first (30 min), then fix search by making the backend use the first field's ID as the title key or implementing a multi-field icontains OR query. Do drop zone hints and blur validation as part of the same phase since they touch the same components.

---

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Vue 3 / Nuxt 3 | (existing) | Frontend component framework | Project standard — all kanban components use it |
| Vuex | (existing) | State management (kanban store) | Project standard — `pipe/kanban` store already exists |
| lodash/debounce | (existing) | 300ms search debounce | Already imported in `KanbanFilterBar.vue` |
| Django REST Framework | (existing) | Backend API serialization | Project standard |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Django JSONField lookups | (built-in) | `data__<key>__icontains` queries | All card data filtering — already used in `KanbanBoardView` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `data__<field_id>__icontains` per field | Full-text search index | Full-text index is overkill for this; JSONField icontains works for small-medium datasets |
| Multi-field OR query | Single field title search | CONTEXT.md requires searching across all text fields, not just title |

**Installation:** No new packages needed.

---

## Architecture Patterns

### Data Key Format (CRITICAL)

The card `data` JSONField uses **numeric-string field IDs** as keys throughout the entire stack:

```python
# Backend model comment (models.py line 73)
data = models.JSONField(default=dict)  # {str(field_id): value}

# Backend rule check (rule_types.py line 27)
value = card.data.get(str(rule.field_id))  # e.g., "42"

# Backend search (kanban/views.py line 111) — THIS IS THE BUG
base_card_qs = base_card_qs.filter(data__title__icontains=search)
# Should be: base_card_qs = base_card_qs.filter(data__42__icontains=search)
```

```javascript
// Frontend PipeCardItem.vue cardTitle computed (line 69)
const val = this.card.data[String(firstField.id)]  // correct: "42"

// Frontend RuleFillModal.initFieldValues (lines 148-151)
values[field.field_id] =
  this.card?.data?.[`field_${field.field_id}`] ||  // WRONG: "field_42"
  this.card?.data?.[field.field_id] ||              // WRONG: 42 (integer, not string)
  ''
// Correct: this.card?.data?.[String(field.field_id)]  // "42"
```

### Pattern 1: Backend Error Response Key (Bug 1 fix target)

**What:** `CardMoveView.post` returns `failed_rules` in the error body. Frontend reads `missing_fields`.

```python
# backend/src/baserow/contrib/pipe/api/cards/views.py line 383-389
return Response(
    {
        "error": ERROR_PHASE_RULE_VIOLATION[0],
        "detail": ERROR_PHASE_RULE_VIOLATION[2],
        "failed_rules": e.failed_rules,   # <-- backend sends this key
    },
    status=ERROR_PHASE_RULE_VIOLATION[1],
)
```

```javascript
// web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue line 303
const missingFields = error?.response?.data?.missing_fields || []
// Should be: error?.response?.data?.failed_rules || []
```

Fix: change `missing_fields` to `failed_rules` in `PipeKanbanBoard.vue`. Also update `RuleFillModal.submit` line 199 which reads `err?.response?.data?.missing_fields` — same fix there.

### Pattern 2: Backend Search Key Resolution (Bug 2 fix target)

**What:** Search must use dynamic field ID key, not a hardcoded `"title"` key.

**Option A — single title field (first field in pipe's field list):**
```python
# kanban/views.py — after fetching fields
from baserow.contrib.pipe.handler import PipeFieldHandler
if search:
    fields = PipeFieldHandler.list_fields(pipe)  # already called later in the view
    if fields:
        title_field = fields.order_by('order').first()
        key = f"data__{title_field.id}__icontains"
        base_card_qs = base_card_qs.filter(**{key: search})
```

**Option B — OR across all text-type fields (per CONTEXT.md decision):**
```python
from django.db.models import Q
if search:
    fields = PipeFieldHandler.list_fields(pipe)
    text_fields = [f for f in fields if f.field_type in ('text', 'long_text')]
    if text_fields:
        q = Q()
        for f in text_fields:
            q |= Q(**{f"data__{f.id}__icontains": search})
        base_card_qs = base_card_qs.filter(q)
```

CONTEXT.md decision locked: "Search matches against card title AND text-type field values." Use **Option B**.

The `fields` queryset is already fetched at the bottom of `PipeKanbanBoardView.get` (line 167). Restructure so fields are fetched earlier (before card filtering) and reused.

### Pattern 3: Partial Save on Cancel (CONTEXT.md locked decision)

When the user cancels the rule modal, any typed values should be saved to the card. This means `RuleFillModal` must PATCH the card with whatever the user typed before emitting `close`. Current `cancel` button just emits `close` without saving.

```javascript
// RuleFillModal.vue — new cancelAndSave method
async cancelAndSave() {
  const patchData = {}
  for (const field of this.missingFields) {
    const val = this.fieldValues[field.field_id]
    if (val !== undefined && String(val).trim() !== '') {
      patchData[String(field.field_id)] = val  // MUST use String(field_id) as key
    }
  }
  if (Object.keys(patchData).length > 0) {
    try {
      await this.service.updateCard({ cardId: this.card.id, data: patchData })
    } catch (_) { /* silent — cancel should not fail */ }
  }
  this.$emit('close')
},
```

### Pattern 4: Blur Validation (CONTEXT.md locked decision)

Per decisions: "Validation triggers on blur (when user leaves a field)." Current modal has no blur handlers. Each field input needs `@blur="validateField(field.field_id)"`.

```javascript
validateField(fieldId) {
  const val = this.fieldValues[fieldId]
  if (val === undefined || String(val).trim() === '') {
    this.$set(this.fieldErrors, String(fieldId), this.$t('ruleModal.fieldRequired'))
  } else {
    this.$delete(this.fieldErrors, String(fieldId))
  }
},
```

Note: Vue 3 uses `this.fieldErrors[fieldId] = ...` and `delete this.fieldErrors[fieldId]` or reactive object spread — no `$set`/`$delete` in Vue 3. Use direct property assignment since `fieldErrors` is defined in `data()` as a plain object.

### Pattern 5: Drop Zone Hints (CONTEXT.md locked decision)

PhaseColumn already has `phase-column--drop-valid` and `phase-column--drop-source` CSS classes and `isValidDropTarget` computed prop. The hint needs to show ONLY when dragging AND the column has active rules. Backend phase rules are not currently stored in the Vuex kanban state — they would need to be fetched or the phase objects extended.

**Pragmatic approach:** Fetch phase rules as part of `fetchBoard` response. Backend `PipeKanbanBoardView` already includes field definitions. Extend it to include per-phase rule metadata (count of active rules per phase, or a boolean `has_rules`). PhaseColumn computes `hasRules` from phase data and shows a visual hint when `isDragging && hasRules`.

Alternative: Lazy fetch rules only when drag starts (adds latency). Prefer including in board response.

### Anti-Patterns to Avoid

- **Using integer keys for card data:** `card.data[field.field_id]` where `field_id` is a JS number will miss all matches since JSON keys are always strings. Always `String(field.field_id)`.
- **Using `"field_${field_id}"` format:** Nothing in the system uses the `field_` prefix. The backend stores and reads bare numeric-string keys. The `initFieldValues` bug in `RuleFillModal` shows this mistake.
- **Hardcoding `"title"` or `"name"` as data keys:** Cards do not have a canonical `"title"` key. Title is always the first field's value at its numeric-string key.
- **Making `missing_fields` a backend alias:** Do not rename the backend key to `missing_fields`. Fix the frontend to read `failed_rules`. Changing the backend would break the existing documented API contract.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Debounce in search | Custom timer | `lodash/debounce` (already imported) | Already used in `KanbanFilterBar` |
| Multi-field search | ElasticSearch integration | Django `Q()` OR query across JSONField keys | Sufficient for current data scale; no infra change |
| Modal animation | Custom CSS transitions | Vue `<transition>` or simple CSS | Minor UX requirement — keep it simple |

---

## Common Pitfalls

### Pitfall 1: Wrong Key Format in patchData (RuleFillModal)
**What goes wrong:** `patchData[field.field_id]` uses integer key. Backend `UpdateCardSerializer` accepts a `DictField` which JSON-encodes with string keys, but the card's existing data uses string keys (`"42"` not `42`). Django's `JSONField.filter(data__42__icontains=...)` requires a string path. When updating, the backend does `card.data.update(incoming)` — a dict with integer key `{42: "val"}` will create a new integer key that never matches the string-keyed lookup.
**Why it happens:** JavaScript numbers are transparently coerced in object access (`obj[42]` === `obj["42"]`) but Python distinguishes them.
**How to avoid:** In `RuleFillModal.submit`, use `String(field.field_id)` as the patch key.
**Warning signs:** After submitting modal, re-triggering the move still shows the same rule violation despite the user filling the field.

### Pitfall 2: `failed_rules` vs `missing_fields` Propagation
**What goes wrong:** Both `PipeKanbanBoard.onMouseUp` AND `RuleFillModal.submit` read `missing_fields`. If only one is fixed, the modal opens but the retry path still fails.
**How to avoid:** Fix both locations — `PipeKanbanBoard.vue` line 303 and `RuleFillModal.vue` line 199.

### Pitfall 3: Search Field Fetch Order
**What goes wrong:** Backend `PipeKanbanBoardView` currently fetches fields at the end of the view (line 167), after card queries are done. If search resolution moves to use field data, the fields must be fetched BEFORE building the card queryset.
**How to avoid:** Hoist the `PipeFieldHandler.list_fields(pipe)` call to the top of the view, before the card queryset is built.

### Pitfall 4: Empty Fields List Edge Case in Search
**What goes wrong:** If a pipe has no fields defined yet, `text_fields` is empty, and the search silently returns all cards (no filter applied). User types in search bar and sees no change.
**How to avoid:** If `text_fields` is empty and search is non-empty, return an empty result set per phase (all phases show 0 cards). This is consistent with "non-matching cards hidden entirely."

### Pitfall 5: Vue 3 Reactive Object Updates
**What goes wrong:** In Vue 3 (Nuxt 3), `this.$set(this.fieldErrors, key, val)` does not exist. Direct property assignment (`this.fieldErrors[key] = val`) IS reactive if `fieldErrors` is defined via `ref({})` or the Composition API, but with Options API `data()`, direct assignment to a new key IS reactive in Vue 3 (unlike Vue 2).
**How to avoid:** Use direct assignment since this is Vue 3. Verify with a console log that the `fieldErrors` object updates reactively.

### Pitfall 6: Drop Zone Rules Require Phase Data Fetch
**What goes wrong:** Phase objects in Vuex kanban store do not currently carry rule metadata (only `{id, name, order, is_done_phase}`). Showing drop zone hints requires knowing whether a phase has active rules.
**How to avoid:** Extend the `KanbanBoardSerializer` or the board view response to include `rule_count` (integer) per phase. In the `fetchBoard` action, persist it in the phase objects. `PhaseColumn` then has it available without an extra API call.

---

## Code Examples

### Fix 1: PipeKanbanBoard.vue — failed_rules key
```javascript
// web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue
// Line ~303 — onMouseUp error handler
if (errCode === 'ERROR_PHASE_RULE_VIOLATION') {
  const missingFields = error?.response?.data?.failed_rules || []  // WAS: missing_fields
  const targetPhase = this.phases.find((p) => p.id === targetPhaseId)
  this.ruleFillData = {
    card,
    targetPhaseId,
    targetPhaseName: targetPhase?.name || `Phase ${targetPhaseId}`,
    missingFields,
  }
}
```

### Fix 2: RuleFillModal.vue — failed_rules key + String key for patch
```javascript
// web-frontend/modules/pipe/components/kanban/RuleFillModal.vue

// initFieldValues: use String(field_id) for data lookup
initFieldValues() {
  const values = {}
  for (const field of this.missingFields || []) {
    values[field.field_id] = this.card?.data?.[String(field.field_id)] || ''
  }
  return values
},

// submit: use String key in patchData
async submit() {
  const patchData = {}
  for (const field of this.missingFields) {
    patchData[String(field.field_id)] = this.fieldValues[field.field_id]
  }
  await this.service.updateCard({ cardId: this.card.id, data: patchData })

  // ... rest of submit unchanged ...

  // Error handling: fix the retry key too
  const remaining = err?.response?.data?.failed_rules || []  // WAS: missing_fields
},
```

### Fix 3: Backend search — resolve field ID for title lookup
```python
# backend/src/baserow/contrib/pipe/api/kanban/views.py
# Move field fetch before card queryset construction

from baserow.contrib.pipe.handler import PipeFieldHandler
from django.db.models import Q

# After permission check, fetch fields early:
pipe_fields = list(PipeFieldHandler.list_fields(pipe).order_by('order'))

# ... pagination params ...

base_card_qs = Card.objects.filter(pipe=pipe, trashed=False)

# ... filter__ params (unchanged) ...

# Apply search across all text-type fields
search = request.GET.get("search", "").strip()
if search:
    text_field_types = ('text', 'long_text')  # adjust based on PipeField.field_type choices
    text_fields = [f for f in pipe_fields if f.field_type in text_field_types]
    if text_fields:
        q = Q()
        for f in text_fields:
            q |= Q(**{f"data__{f.id}__icontains": search})
        base_card_qs = base_card_qs.filter(q)
    else:
        # No text fields — return empty (can't search)
        base_card_qs = base_card_qs.none()

# ... rest of view unchanged ...

# At the bottom, reuse pipe_fields instead of re-fetching:
response_data["fields"] = PipeFieldSerializer(pipe_fields, many=True).data
```

### Fix 4: Partial save on cancel (RuleFillModal.vue)
```javascript
async cancelAndSave() {
  // Save any typed values before closing (locked decision: partial save on cancel)
  const patchData = {}
  for (const field of this.missingFields) {
    const val = this.fieldValues[field.field_id]
    if (val !== undefined && String(val).trim() !== '') {
      patchData[String(field.field_id)] = val
    }
  }
  if (Object.keys(patchData).length > 0 && !this.submitting) {
    try {
      await this.service.updateCard({ cardId: this.card.id, data: patchData })
    } catch (_) {
      // Silent — cancel should not surface save errors
    }
  }
  this.$emit('close')
},
```

### Fix 5: Drop zone hints — backend extension
```python
# kanban/views.py — inside the per-phase loop:
from baserow.contrib.pipe.models import PhaseRule
active_rule_count = PhaseRule.objects.filter(phase=phase, is_active=True).count()

result[str(phase.id)] = {
    "id": phase.id,
    "name": phase.name,
    "order": phase.order,
    "is_done_phase": phase.is_done_phase,
    "has_rules": active_rule_count > 0,  # NEW
    # ... rest unchanged
}
```

```javascript
// kanban store fetchBoard action — extend phase object:
phases.push({
  id: col.id,
  name: col.name,
  order: col.order,
  is_done_phase: col.is_done_phase,
  has_rules: col.has_rules || false,  // NEW
})
```

```javascript
// PhaseColumn.vue — computed:
hasRules() {
  return this.phase.has_rules === true
},

isDropZoneWithRules() {
  return this.isDragging && this.hasRules && !this.isSourceColumn
},
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hardcoded `"title"` key | Numeric-string field ID key (`"42"`) | Phase 2 (card models) | All field lookups must use `String(field.id)` |
| `missing_fields` key in error response | `failed_rules` key | Phase 4 (phase rules) | Frontend error handler reads wrong key |

**Deprecated/outdated:**
- `card.data?.title` fallback in `PipeCardItem.cardTitle`: works for old demo data, but all real cards use numeric-string keys. Safe to keep as fallback but should not be relied upon.

---

## Open Questions

1. **PipeField.field_type string values for text fields**
   - What we know: `PipeField` has a `field_type` column (from `PipeFieldSerializer` and `fieldTypes.js`)
   - What's unclear: Exact string values for text field types — `"text"`, `"long_text"`, etc.
   - Recommendation: Read `/backend/src/baserow/contrib/pipe/fields/field_types.py` or `models.py` to confirm field type strings before implementing the OR search query. The field type values must match exactly.

2. **KanbanBoardSerializer — does it pass-through dynamic phase keys?**
   - What we know: `KanbanBoardSerializer` is defined in `api/kanban/serializers.py` (not yet read)
   - What's unclear: Whether adding `has_rules` to the `result` dict will automatically be serialized or if the serializer needs updating
   - Recommendation: Read `api/kanban/serializers.py` before planning. If it uses a fixed schema, it needs a `has_rules` field added. If it's a pass-through, no change needed.

3. **Blur validation: Vue 3 Options API reactive object mutation**
   - What we know: `fieldErrors` is initialized as `{}` in `data()`. Vue 3 Options API wraps data in a reactive proxy.
   - What's unclear: Whether direct property assignment to a new key triggers reactivity without `Vue.set` in the specific Nuxt 3 / Vue 3 version this project uses.
   - Recommendation: Use `this.fieldErrors = { ...this.fieldErrors, [fieldId]: message }` (spread pattern) for guaranteed reactivity regardless of Vue version details.

---

## Validation Architecture

> `nyquist_validation` not found in config.json — skipping this section.

---

## Sources

### Primary (HIGH confidence)
- Direct codebase inspection: `backend/src/baserow/contrib/pipe/api/cards/views.py` — CardMoveView returns `failed_rules`
- Direct codebase inspection: `web-frontend/modules/pipe/components/kanban/PipeKanbanBoard.vue` — reads `missing_fields`
- Direct codebase inspection: `backend/src/baserow/contrib/pipe/rule_types.py` — `card.data.get(str(rule.field_id))`
- Direct codebase inspection: `backend/src/baserow/contrib/pipe/models.py` — `data = models.JSONField(default=dict)  # {str(field_id): value}`
- Direct codebase inspection: `backend/src/baserow/contrib/pipe/api/kanban/views.py` — `data__title__icontains=search` bug
- Direct codebase inspection: `web-frontend/modules/pipe/components/kanban/RuleFillModal.vue` — `field_${field.field_id}` key bug

### Secondary (MEDIUM confidence)
- Django JSONField documentation (training data): `data__<key>__icontains` syntax for nested lookups — verified by existing usage in `CardListView` (lines 116-123)

### Tertiary (LOW confidence)
- None

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — no external libraries needed; all existing project dependencies
- Architecture: HIGH — all findings from direct source code inspection, no inference
- Pitfalls: HIGH — all pitfalls derived from concrete code mismatches found in the files

**Research date:** 2026-02-26
**Valid until:** Stable — until the files listed above change. Key mismatches are in stable, merged code.
