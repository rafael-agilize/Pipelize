# Phase 6: Start Form - Research

**Researched:** 2026-02-25
**Domain:** Form configuration model, public unauthenticated endpoint, card creation via form submission, Vue 3 Nuxt 3 form UI with drag-to-reorder field ordering
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Form Configuration UX**
- Checkbox list of all pipe fields with on/off toggles — admin selects which fields appear
- Custom drag-to-reorder for form field order (independent from pipe field order)
- Required/optional inherits from the pipe field settings — no per-form override
- Admin can set a custom form title and optional description text at the top

**Public Link & Guest Experience**
- Clean standalone page with minimal Baserow branding ("Powered by Baserow" footer)
- No app navigation or chrome — just form title, description, and fields
- Admin can toggle the public link on/off at any time (disabled link shows "form unavailable")
- URL uses a random token only (e.g., `/form/abc123xyz`) — no human-readable slug
- Anti-spam via server-side rate limiting per IP only — no CAPTCHA for v1

**Form Presentation & Layout**
- Single scrollable page — all fields visible at once, no multi-step wizard
- Field labels show the field name plus optional admin-configured help text (muted text below label)
- Each pipe field type maps to its natural form input (text→input, single-select→dropdown, date→date picker, etc.)
- Form is centered on the page with a comfortable max-width (~600px) for good readability on desktop and mobile

**Submission Behavior**
- On success: form is replaced by a confirmation message ("Your submission was received")
- Confirmation page includes a "Submit another response" link that resets the form
- Validation errors shown inline per field (red border + error message below the field)
- Logged-in users can access the form via a button in the pipe UI (e.g., "New card via form") — opens in modal or side panel

### Claude's Discretion
- Loading states and skeleton design
- Exact spacing, typography, and visual polish
- Error state handling for network/server failures
- Field type-to-input mapping details for edge cases
- Form modal/panel implementation for in-app access

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| FORM-01 | Admin can configure a Start Form for a pipe with selected initial fields | `StartForm` model with `field_options` JSONField + admin config API endpoints + Vue admin panel with checkbox list |
| FORM-02 | User can create a card via the Start Form (captures required initial data) | Authenticated form submission endpoint → `CardHandler.create_card()` in Phase 1 of pipe |
| FORM-03 | Start Form can be shared as a public link (guest access without Baserow account) | `public=BooleanField`, `token=SlugField(default=secrets.token_urlsafe)`, `AllowAny` permission class, IP-based rate limiting |
| FORM-04 | Start Form submissions create cards in the first phase automatically | Submission handler fetches `Phase.objects.filter(pipe=pipe).order_by("order").first()` and calls `CardHandler.create_card()` with `user=None` for guest |
</phase_requirements>

---

## Summary

Phase 6 implements a Start Form — a configurable intake mechanism that allows pipe admins to define which fields appear on a form, and optionally share that form publicly so external guests can submit it without a Baserow account. The submission always creates a card in the first phase of the pipe.

This phase has a very clear precedent in the codebase: Baserow's existing Database `FormView` feature (under `baserow.contrib.database`) already solves virtually the same problem — a public-accessible form backed by a token/slug that creates rows in a table. The architectural pattern is battle-tested: a model with a `slug` field using `secrets.token_urlsafe`, `AllowAny` permission on submission endpoints, and a standalone frontend page at `/form/<token>`. The pipe Start Form should follow this exact pattern rather than inventing something new.

The primary divergence from `FormView` is that Start Form is **pipe-bound** (not view-bound) and always targets **the first phase** rather than a table. The form configuration model (`StartForm`) lives alongside the pipe models, references pipe fields by their field IDs stored in the Card's `data` JSONField, and uses `CardHandler.create_card()` for submission — the same handler already used by authenticated card creation in Phase 2.

For frontend, the drag-to-reorder admin UI for field ordering must use Baserow's built-in `v-sortable` directive (`web-frontend/modules/core/directives/sortable.js`), which is the project-standard for any drag-and-drop reordering. The public guest form page follows the pattern of `modules/database/pages/form.vue` — a standalone Nuxt route registered via `extendPages()` in the pipe module.

**Primary recommendation:** Model `StartForm` after `FormView` — same slug/token pattern, same `AllowAny` on submission endpoints, same frontend standalone page approach. Reuse `CardHandler.create_card()` with `user=None` for guest submissions, and use `Phase.objects.filter(pipe=pipe).order_by("order").first()` to resolve the first phase at submission time.

---

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Django + DRF | project-standard | Backend model, API views, serializers | All pipe endpoints use this |
| `secrets.token_urlsafe` | stdlib | Generate random public token | Used by `View.slug` in Baserow core (verified in `views/models.py:100`) |
| `rest_framework.permissions.AllowAny` | project-standard | Unauthenticated endpoint access | Used by `SubmitFormViewView` in database form API |
| `rest_framework.throttling.SimpleRateThrottle` | project-standard | IP-based rate limiting for guest endpoint | Baserow's `ConcurrentUserRequestsThrottle` already extends it; AnonRateThrottle follows same pattern |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `CardHandler.create_card()` | internal | Card creation with audit trail and sequential numbering | Reuse directly; already handles `select_for_update` for `next_card_number` |
| `v-sortable` directive | internal | Drag-to-reorder form field order | Use for admin sidebar field ordering (same as `FormViewSidebar.vue`) |
| Nuxt 3 `extendPages()` | project-standard | Register standalone guest form route | Used by `database/module.js` to register `/form/:slug` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `secrets.token_urlsafe` | `uuid4().hex` | `token_urlsafe` produces URL-safe base64, uuid4 is a different format; both are fine, `token_urlsafe` matches Baserow's existing `View.slug` pattern |
| `SimpleRateThrottle` subclass | `django-ratelimit` | `django-ratelimit` is not in the project; `SimpleRateThrottle` is already imported and is the correct approach |
| `AllowAny` permission | Custom token auth | No token auth is needed; slug-as-token IS the access control |

---

## Architecture Patterns

### Recommended Project Structure

**Backend additions:**
```
backend/src/baserow/contrib/pipe/
├── models.py              # Add StartForm, StartFormFieldOption
├── handler.py             # Add StartFormHandler
├── exceptions.py          # Add StartFormNotFoundError, StartFormDisabledError
├── operations.py          # Add StartForm operation types
├── signals.py             # (optional) start_form_submitted signal
├── api/
│   ├── urls.py            # Add start_form routes
│   └── start_form/
│       ├── __init__.py
│       ├── views.py       # StartFormConfigView, PublicStartFormView, SubmitStartFormView
│       ├── serializers.py # StartFormSerializer, StartFormFieldOptionSerializer, etc.
│       └── errors.py      # ERROR_START_FORM_NOT_FOUND, ERROR_START_FORM_DISABLED
└── migrations/
    └── 0XXX_start_form.py
```

**Frontend additions:**
```
web-frontend/modules/pipe/
├── pages/
│   └── startForm.vue          # Standalone public guest form page
├── components/
│   ├── StartFormConfigPanel.vue   # Admin field selection + drag-to-reorder
│   ├── StartFormField.vue         # Single field row in admin config
│   ├── StartFormGuestField.vue    # Field input rendered in guest form
│   ├── StartFormSubmitted.vue     # Confirmation screen
│   └── StartFormPoweredBy.vue    # "Powered by Baserow" footer
├── services/
│   └── startForm.js              # API calls: getMetaInformation(), submit()
└── module.js                      # Register /form/:token route via extendPages()
```

### Pattern 1: StartForm Model with `secrets.token_urlsafe`

**What:** A `StartForm` model bound one-to-one with a pipe. Stores form metadata (title, description, active status, public token) plus an ordered list of enabled field IDs in a JSONField.

**When to use:** Simple field ordering stored as ordered list in JSONField is sufficient here because pipe fields don't have complex M2M options like `FormViewFieldOptions.allowed_select_options`. A JSONField avoids a separate join table.

**Example:**
```python
# Source: Verified pattern from backend/src/baserow/contrib/database/views/models.py:99-103
import secrets
from django.db import models

class StartForm(models.Model):
    pipe = models.OneToOneField(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="start_form"
    )
    title = models.CharField(max_length=255, blank=True, db_default="")
    description = models.TextField(blank=True, db_default="")
    # field_options: ordered list of enabled field configs
    # [{"field_id": 1, "help_text": "..."}, {"field_id": 3, "help_text": ""}]
    field_options = models.JSONField(default=list)
    public = models.BooleanField(default=False, db_index=True)
    token = models.SlugField(
        default=secrets.token_urlsafe,
        unique=True,
        db_index=True,
    )

    class Meta:
        app_label = "pipe"
```

### Pattern 2: Public Submission Endpoint (AllowAny + IP Rate Limiting)

**What:** `SubmitStartFormView` with `permission_classes = (AllowAny,)`. Rate limiting via a `SimpleRateThrottle` subclass that uses the client IP as cache key.

**When to use:** All guest/public form submission endpoints in Baserow use `AllowAny`. Rate limiting must be scoped to the submit endpoint only (not the GET meta endpoint).

**Example:**
```python
# Source: Verified pattern from database/api/views/form/views.py:59-60, 187
from rest_framework.permissions import AllowAny
from rest_framework.throttling import SimpleRateThrottle

class StartFormAnonThrottle(SimpleRateThrottle):
    scope = "start_form_anon"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),  # uses REMOTE_ADDR or X-Forwarded-For
        }

class SubmitStartFormView(APIView):
    permission_classes = (AllowAny,)
    throttle_classes = [StartFormAnonThrottle]

    def post(self, request, token: str):
        form = StartFormHandler.get_public_form_by_token(token)
        # create card in first phase ...
```

Add rate to settings:
```python
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["start_form_anon"] = "20/hour"
```

### Pattern 3: Guest Card Creation with `user=None`

**What:** `CardHandler.create_card()` supports `user=None` for guest submissions. The audit trail entry stores `user_id=None` and `user_name="Guest"`.

**When to use:** Any submission from a user without a Baserow account. The card's `created_by` FK is already `null=True` (verified in `models.py:62`).

**Example:**
```python
# Source: Verified from backend/src/baserow/contrib/pipe/handler.py:242-284
# CardHandler.create_card() already handles user=None because:
# - created_by FK is null=True, on_delete=SET_NULL (models.py:62)
# - CardPhaseHistory.user_id is PositiveIntegerField(null=True) (models.py:87)
# Only change needed: guard user.pk access in CardPhaseHistory creation

# In handler.py create_card(), change:
user_id = user.pk if user else None
user_name = user.first_name if user else "Guest"
CardPhaseHistory.objects.create(
    card=card,
    user_id=user_id,
    user_name=user_name,
    event_type="card_created",
    metadata={"phase_id": phase.pk, "phase_name": phase.name, "via_start_form": True},
)
```

### Pattern 4: Resolving "First Phase" at Submission Time

**What:** The first phase is determined by `order` at submission time, not stored statically. This is safe because phases are ordered by `order` ascending.

**When to use:** Always — dynamic resolution is more robust than caching a phase ID in the StartForm model, since the first phase can change if phases are reordered.

**Example:**
```python
# Source: Verified from backend/src/baserow/contrib/pipe/models.py:36 (ordering = ("order",))
def get_first_phase(pipe):
    first = Phase.objects.filter(pipe=pipe).order_by("order").first()
    if first is None:
        raise NoPhaseAvailableError("The pipe has no phases configured.")
    return first
```

### Pattern 5: Frontend Standalone Guest Form Route

**What:** Register `/form/:token` as a Nuxt route in the pipe module via `extendPages()`. The page loads form metadata from the API, renders fields, and handles submission.

**When to use:** Matches exactly how the database module registers `/form/:slug` (verified in `modules/database/routes.js`).

**Example:**
```javascript
// Source: Verified from web-frontend/modules/database/module.js:73-75
// In web-frontend/modules/pipe/module.js:
import path from 'path'

extendPages((pages) => {
  pages.push({
    name: 'pipe-start-form',
    path: '/form/:token',
    file: path.resolve(__dirname, 'pages/startForm.vue'),
  })
})
```

Note: This route uses `/form/:token` which conflicts with the database module's `/form/:slug`. The pipe form must use a different path prefix, e.g., `/pipe-form/:token` or `/start-form/:token`. Confirm during planning.

### Pattern 6: Admin Field Drag-to-Reorder

**What:** The admin config panel lists pipe fields as draggable rows. The `v-sortable` directive is applied to each field row; its `update` callback POSTs the new ordered field list to the API.

**When to use:** Verified pattern from `FormViewSidebar.vue:42` which uses `v-sortable` for the exact same use case. The directive is already registered globally.

**Example:**
```html
<!-- Source: Verified from FormViewSidebar.vue using v-sortable -->
<div
  v-for="field in enabledFields"
  :key="field.id"
  v-sortable="{ id: field.id, update: updateFieldOrder, handle: '.drag-handle' }"
>
  <StartFormField :field="field" @toggle="toggleField" />
</div>
```

### Anti-Patterns to Avoid

- **Storing first_phase_id in StartForm:** Dynamic resolution at submission time is more robust — don't cache the phase ID as it becomes stale when phases are reordered.
- **Using `IsAuthenticated` on the public submission endpoint:** Guest users have no auth token. Use `AllowAny` with token-based access control (the random `token` field IS the access control).
- **Calling `check_permissions()` for guest submissions:** No workspace permission check for anonymous users — the token validates access. For in-app (logged-in) submissions, check `CreateCardOperationType` as normal.
- **Using a human-readable slug or pipe name in the URL:** Decision is locked: random token only (e.g., `secrets.token_urlsafe`). Do not use pipe name or sequential ID.
- **Separate "form view" type in the View registry:** `StartForm` is NOT a `View` subclass. It is its own model bound to the `Pipe`, not to a `Table`. Do not attempt to extend the database View registry.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Drag-to-reorder field ordering | Custom JS drag logic | `v-sortable` directive (`core/directives/sortable.js`) | Already handles auto-scroll, keyboard cancel, position indicator — 300 lines of battle-tested code |
| Sequential card numbering | Manual counter with lock | `CardHandler.create_card()` | Already uses `select_for_update(of=("self",))` on Pipe to prevent race conditions |
| Random public token | `uuid4()` or manual | `secrets.token_urlsafe` | Cryptographically secure URL-safe token, matches `View.slug` pattern exactly |
| IP-based rate limiting | Redis counter | `SimpleRateThrottle` subclass | DRF's throttling system handles cache key, REMOTE_ADDR/X-Forwarded-For extraction, and 429 responses |
| "Powered by Baserow" footer | Custom component | Copy `FormViewPoweredBy.vue` pattern | Branding component already designed; use same pattern |

**Key insight:** The database `FormView` has already solved every hard sub-problem of public form access. The pipe Start Form should mirror that architecture, not reinvent it.

---

## Common Pitfalls

### Pitfall 1: Route Collision Between Database Form and Pipe Start Form

**What goes wrong:** Both modules register routes at `/form/:slug` and `/form/:token`. Nuxt 3 will use the first registered match, silently breaking one of them.

**Why it happens:** The database module registers `/form/:slug` for its form view. If pipe module also registers `/form/:token`, there's a collision.

**How to avoid:** Use a different path prefix for the pipe Start Form. Recommended: `/start-form/:token`. Verify during 06-01 planning that no other module uses that prefix.

**Warning signs:** Guest form page loads the database form UI instead of the pipe form, or throws a 404 because the wrong route handled the request.

### Pitfall 2: `user.pk` Access When `user=None` in CardHandler

**What goes wrong:** `CardHandler.create_card()` currently calls `user.pk` and `user.first_name` unconditionally for the `CardPhaseHistory` audit entry. Guest submissions with `user=None` will raise `AttributeError`.

**Why it happens:** Phase 2 implemented `create_card()` assuming all callers are authenticated users.

**How to avoid:** Guard all user attribute accesses: `user_id = user.pk if user else None` and `user_name = user.first_name if user else "Guest"`. This is a minor change to the existing handler method.

**Warning signs:** `AttributeError: 'NoneType' object has no attribute 'pk'` in test or at runtime when submitting the public form.

### Pitfall 3: No Phase Available on Submission

**What goes wrong:** A pipe with no phases configured receives a form submission. `Phase.objects.filter(pipe=pipe).order_by("order").first()` returns `None`, and calling `CardHandler.create_card()` with `phase=None` produces a DB integrity error.

**Why it happens:** Pipes can theoretically have no phases if all phases were deleted (though the UI should prevent this).

**How to avoid:** Add a `NoPhaseAvailableError` exception and check explicitly: `if first is None: raise NoPhaseAvailableError(...)`. Return HTTP 409 or 503 with a clear message to the guest.

**Warning signs:** IntegrityError from NOT NULL constraint on `Card.current_phase_id`.

### Pitfall 4: Rate Limit Setting Not Registered

**What goes wrong:** `StartFormAnonThrottle` references `scope = "start_form_anon"` but `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]` does not have that key. DRF raises `ImproperlyConfigured`.

**Why it happens:** DRF requires throttle scope names to be pre-registered in settings.

**How to avoid:** Add to `base.py` settings:
```python
REST_FRAMEWORK.setdefault("DEFAULT_THROTTLE_RATES", {})
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["start_form_anon"] = "20/hour"
```

Adjust rate via env var pattern: `PIPE_START_FORM_RATE_LIMIT = os.getenv("PIPE_START_FORM_RATE_LIMIT", "20/hour")`.

**Warning signs:** `ImproperlyConfigured: No throttle rate set for 'start_form_anon'` on first request.

### Pitfall 5: In-App Form Button Creates Card in Wrong Phase

**What goes wrong:** The logged-in "New card via form" button bypasses the Start Form submission endpoint and directly calls the card list endpoint, skipping form validation.

**Why it happens:** Developer shortcuts the form by reusing the direct card creation endpoint without running field validation against the form's field_options.

**How to avoid:** Even for in-app submissions, route through the same `SubmitStartFormView` endpoint with the user's auth token. This ensures validation is consistent between guest and logged-in submissions.

**Warning signs:** Required fields on the form are skipped when a logged-in user submits.

### Pitfall 6: Field Options JSONField Becomes Stale After Field Deletion

**What goes wrong:** `StartForm.field_options` stores `field_id` values. If a pipe field is deleted, orphaned field IDs remain in the JSONField and cause KeyErrors or missing fields on the form.

**Why it happens:** There's no FK cascade when a pipe field (stored in JSONField) is removed.

**How to avoid:** In the StartForm GET endpoint, filter `field_options` against currently existing field IDs in the pipe at read time, not at write time. Log a warning if stale field IDs are found.

**Warning signs:** Form renders with fewer fields than configured, or backend raises `KeyError` when resolving field IDs.

---

## Code Examples

Verified patterns from the existing codebase:

### Token Generation (matches existing View.slug pattern)
```python
# Source: backend/src/baserow/contrib/database/views/models.py:99-100
import secrets

token = models.SlugField(
    default=secrets.token_urlsafe,
    unique=True,
    db_index=True,
)
```

### AllowAny Guest Endpoint
```python
# Source: backend/src/baserow/contrib/database/api/views/form/views.py:59-60
from rest_framework.permissions import AllowAny

class SubmitStartFormView(APIView):
    permission_classes = (AllowAny,)
```

### Pipe Field Ordering Query (for "first phase")
```python
# Source: Verified from backend/src/baserow/contrib/pipe/models.py:36 ordering=("order",)
first_phase = Phase.objects.filter(pipe=pipe).order_by("order").first()
```

### v-sortable Directive Usage (for admin field reorder)
```html
<!-- Source: Verified from web-frontend/modules/database/components/view/form/FormViewSidebar.vue:42 -->
<div
  v-for="field in enabledFields"
  :key="field.id"
  v-sortable="{ id: field.id, update: handleReorder, handle: '.drag-handle' }"
>
```

### Nuxt Route Registration in Module
```javascript
// Source: Verified from web-frontend/modules/database/module.js:73-75
extendPages((pages) => {
  pages.push({
    name: 'pipe-start-form',
    path: '/start-form/:token',
    file: path.resolve(__dirname, 'pages/startForm.vue'),
  })
})
```

### API Service Pattern for Public Form
```javascript
// Source: Verified from web-frontend/modules/database/services/view/form.js
export default (client) => {
  return {
    getMetaInformation(token) {
      return client.get(`/pipe/start-form/${token}/`)
    },
    submit(token, values) {
      return client.post(`/pipe/start-form/${token}/submit/`, values)
    },
  }
}
```

### Existing CardHandler.create_card() Signature
```python
# Source: Verified from backend/src/baserow/contrib/pipe/handler.py:242
@classmethod
def create_card(cls, user, pipe: Pipe, phase: Phase, data: dict = None) -> Card:
    # user=None is supported because Card.created_by is null=True
    # CardPhaseHistory.user_id is PositiveIntegerField(null=True)
    # CHANGE NEEDED: guard user.pk access in history creation
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Nuxt 2 `this.extendRoutes()` | Nuxt 3 `extendPages()` from `nuxt/kit` | Already migrated in this project | Must use `extendPages()`, not `extendRoutes()` |
| Vuex Options API components | Composition API + `<script setup>` | Nuxt 3 migration | Public form page should use `<script setup>` like `modules/database/pages/form.vue` |
| `asyncData()` hook | `useAsyncData()` composable | Nuxt 3 | Verified: `modules/database/pages/form.vue` already uses `useAsyncData()` |

**Deprecated/outdated:**
- `this.appendPlugin()` / `this.extendRoutes()`: Nuxt 2 API — use `addPlugin()` + `extendPages()` from `nuxt/kit` (already the pattern in `pipe/module.js`)

---

## Open Questions

1. **Route path for the public Start Form page**
   - What we know: The database module occupies `/form/:slug`. The pipe form cannot use the same path.
   - What's unclear: Whether `/start-form/:token` is acceptable, or if a different convention is preferred (e.g., `/pipe/form/:token`).
   - Recommendation: Use `/start-form/:token` as the default in the plan. It is descriptive and avoids the collision.

2. **In-app access UX: modal vs. side panel**
   - What we know: CONTEXT.md marks this as "Claude's Discretion".
   - What's unclear: Whether a slide-over panel (like Baserow's card detail panel) or a modal dialog is more appropriate.
   - Recommendation: Use a slide-over side panel consistent with card detail UX, since the form may have many fields that benefit from vertical scroll space.

3. **Field types not yet covered by pipe field registry**
   - What we know: `fieldTypes.js` defines 5 custom types (Currency, AssigneeSelect, CPF, CNPJ, Connector). Standard Baserow field types (text, number, date, single-select, boolean) are already registered in the database plugin.
   - What's unclear: Which standard Baserow field types pipe fields can use, and whether the form input components for those types work when rendered outside the database table context.
   - Recommendation: In 06-01 planning, explicitly list which field types the form supports and map each to its form input component. Connector fields should be excluded from the form (relationship fields are not appropriate for intake forms).

4. **StartForm created automatically or on-demand?**
   - What we know: The form is "pipe-bound". It's unclear if a `StartForm` record should be auto-created when a pipe is created (lazy initialization) or only when an admin explicitly enables it.
   - What's unclear: If auto-created, the admin sees a form config screen immediately; if on-demand, they see an "Enable Start Form" button first.
   - Recommendation: Auto-create a disabled `StartForm` when the pipe is created (in `PipeApplicationType.init()` or the pipe creation handler). This simplifies the API (always one StartForm per pipe) and avoids null-checks throughout.

---

## Sources

### Primary (HIGH confidence)
- `backend/src/baserow/contrib/database/views/models.py` — `View.slug` with `secrets.token_urlsafe`, `FormView`, `FormViewFieldOptions` model patterns; verified directly
- `backend/src/baserow/contrib/database/api/views/form/views.py` — `AllowAny` permission pattern, GET meta + POST submit endpoints; verified directly
- `backend/src/baserow/contrib/database/api/views/form/serializers.py` — `PublicFormViewSerializer`, `PublicFormViewFieldOptionsSerializer` serializer patterns; verified directly
- `backend/src/baserow/contrib/pipe/models.py` — `Card.created_by` is `null=True`, `CardPhaseHistory.user_id` is `null=True`; verified directly
- `backend/src/baserow/contrib/pipe/handler.py` — `CardHandler.create_card()` signature and audit trail pattern; verified directly
- `backend/src/baserow/throttling.py` — `SimpleRateThrottle` extension pattern; verified directly
- `web-frontend/modules/core/directives/sortable.js` — `v-sortable` directive API and usage; verified directly
- `web-frontend/modules/database/pages/form.vue` — standalone public form page with `useAsyncData()` and `<script setup>`; verified directly
- `web-frontend/modules/database/services/view/form.js` — API service pattern for public form; verified directly
- `web-frontend/modules/database/module.js` — `extendPages()` route registration pattern; verified directly
- `web-frontend/modules/database/routes.js` — `/form/:slug` route confirming path collision risk; verified directly

### Secondary (MEDIUM confidence)
- `backend/src/baserow/config/settings/base.py` — `DEFAULT_THROTTLE_RATES` pattern; verified; note that the setting key must exist before `SimpleRateThrottle` can use the scope

### Tertiary (LOW confidence)
- None

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries verified in the codebase; no external research needed
- Architecture: HIGH — direct precedent in `FormView` / `SubmitFormViewView`; patterns copied from working code
- Pitfalls: HIGH for pitfalls 1-4 (verified from code inspection); MEDIUM for pitfalls 5-6 (identified by analysis, not from prior bug reports)

**Research date:** 2026-02-25
**Valid until:** 2026-04-25 (stable stack; no external dependencies changing)
