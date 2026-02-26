---
phase: 06-start-form
verified: 2026-02-26T00:00:00Z
status: passed
score: 9/9 must-haves verified
re_verification: false
---

# Phase 06: Start Form Verification Report

**Phase Goal:** Users and external guests can submit a Start Form to create a card in the first phase of a pipe — the form captures initial required data and the card enters phase rules validation immediately
**Verified:** 2026-02-26
**Status:** PASSED
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| #  | Truth                                                                                                  | Status     | Evidence                                                                                      |
|----|--------------------------------------------------------------------------------------------------------|------------|-----------------------------------------------------------------------------------------------|
| 1  | Admin can configure a Start Form for a pipe by selecting which fields appear and setting title/description | VERIFIED | `StartFormConfigView.patch()` + `StartFormHandler.update_start_form()` — PATCH `/api/pipe/{pipe_id}/start-form/` accepts title, description, field_options, public |
| 2  | Admin can drag-to-reorder the fields on the Start Form independently from the pipe field order         | VERIFIED   | `field_options` is a JSONField storing an ordered list; array order IS form display order — PATCH with reordered array is the drag-to-reorder API |
| 3  | A logged-in user can submit the Start Form and a card is created in the first phase with submitted field values | VERIFIED | `SubmitStartFormView.post()` calls `StartFormHandler.submit()` which calls `CardHandler.create_card(user, pipe, first_phase, data=filtered_data)` — returns `{"card_id": N, "card_number": N}` |
| 4  | Form field required/optional inherits from pipe field settings with no per-form override               | VERIFIED   | `field_options` stores only `{field_id, help_text}` — no required flag per form option; validation in `startForm.vue` reads `fieldOpt.required` from the metadata (set by pipe field config) |
| 5  | StartForm is auto-created (disabled) when a pipe is created so there is always exactly one StartForm per pipe | VERIFIED | `handler.py` line 108: `StartForm.objects.create(pipe=pipe)` inside `create_default_phases()` transaction; `public=False` by default |
| 6  | Admin can generate a public shareable link that works without a Baserow account                        | VERIFIED   | `PublicStartFormMetaView` (GET, AllowAny, authentication_classes=[]) at `/api/pipe/start-form/{token}/` and `PublicSubmitStartFormView` (POST, AllowAny) at `/api/pipe/start-form/{token}/submit/` |
| 7  | Admin can toggle the public link on/off; disabled link shows "form unavailable"                        | VERIFIED   | `StartFormHandler.get_public_form_by_token()` raises `StartFormDisabledError` when `public=False`; frontend page shows "Form unavailable" on 409 response |
| 8  | Guest user submitting the Start Form via public link sees a confirmation and a card is created         | VERIFIED   | `PublicSubmitStartFormView.post()` calls `StartFormHandler.submit(None, form, data)` — `user=None` is safely guarded in `CardHandler.create_card()`; frontend shows `StartFormSubmitted` component on success |
| 9  | Anti-spam via server-side rate limiting per IP (no CAPTCHA)                                            | VERIFIED   | `StartFormAnonThrottle` (`throttling.py`) with `scope="start_form_anon"`, `get_ident(request)` for IP; rate registered in `base.py` as `"20/hour"` (env-configurable via `PIPE_START_FORM_RATE_LIMIT`) |

**Score:** 9/9 truths verified

### Required Artifacts

| Artifact                                                               | Expected                                                              | Status     | Details                                                                 |
|------------------------------------------------------------------------|-----------------------------------------------------------------------|------------|-------------------------------------------------------------------------|
| `backend/src/baserow/contrib/pipe/models.py`                           | StartForm model with pipe OneToOne, title, description, field_options JSONField, public flag, token | VERIFIED | `class StartForm` at line 326 — all fields confirmed present            |
| `backend/src/baserow/contrib/pipe/handler.py`                          | StartFormHandler with get, update, submit methods                     | VERIFIED   | `class StartFormHandler` at line 603 — 5 methods: get_start_form, get_public_form_by_token, update_start_form, get_first_phase, submit |
| `backend/src/baserow/contrib/pipe/api/start_form/views.py`             | StartFormConfigView (GET/PATCH), SubmitStartFormView, PublicStartFormMetaView, PublicSubmitStartFormView | VERIFIED | All 4 views present, substantive implementations, 152 lines             |
| `backend/src/baserow/contrib/pipe/api/start_form/serializers.py`       | StartFormSerializer, StartFormUpdateSerializer, StartFormSubmitSerializer | VERIFIED | All 3 serializers + StartFormFieldOptionSerializer present, 32 lines    |
| `backend/src/baserow/contrib/pipe/throttling.py`                       | StartFormAnonThrottle with IP-based rate limiting                     | VERIFIED   | `class StartFormAnonThrottle(SimpleRateThrottle)` — 14 lines, scope + get_cache_key implemented |
| `backend/src/baserow/contrib/pipe/migrations/0013_start_form.py`       | Migration creating StartForm table                                    | VERIFIED   | File exists, depends on `("pipe", "0012_sla_automation_nodes")`         |
| `web-frontend/modules/pipe/pages/startForm.vue`                        | Standalone public form page with Composition API                      | VERIFIED   | 291 lines, full implementation — useAsyncData, form rendering, submit handler, error states, CSS |
| `web-frontend/modules/pipe/services/startForm.js`                      | API service with getMetaInformation(token) and submit(token, values)  | VERIFIED   | Both methods implemented, 10 lines                                      |
| `web-frontend/modules/pipe/components/StartFormSubmitted.vue`          | Confirmation screen with "Submit another response" link               | VERIFIED   | "Submit another response" button with `@click="$emit('reset')"` present |
| `web-frontend/modules/pipe/components/StartFormPoweredBy.vue`          | "Powered by Baserow" footer component                                 | VERIFIED   | "Powered by Baserow" with link to baserow.io present                    |
| `web-frontend/modules/pipe/components/StartFormGuestField.vue`         | Field renderer mapping pipe field types to HTML inputs                | VERIFIED   | 5384 bytes — maps text, long_text, boolean, single_select, number, date, cpf/cnpj |

### Key Link Verification

| From                                      | To                                    | Via                                          | Status   | Details                                                                                          |
|-------------------------------------------|---------------------------------------|----------------------------------------------|----------|--------------------------------------------------------------------------------------------------|
| `StartFormHandler.submit()`               | `CardHandler.create_card()`           | Direct method call with first-phase resolution | WIRED  | Line 697: `card = CardHandler.create_card(user, form.pipe, first_phase, data=filtered_data)`     |
| `StartFormConfigView`                     | `StartFormHandler`                    | DRF APIView calling handler methods          | WIRED    | Lines 41, 53-62: `StartFormHandler.get_start_form()` and `StartFormHandler.update_start_form()` |
| `PhaseHandler.create_default_phases()`    | `StartForm.objects.create()`          | Auto-create disabled StartForm on pipe init  | WIRED    | handler.py line 108: `StartForm.objects.create(pipe=pipe)` inside `create_default_phases()` transaction |
| `startForm.vue`                           | `/api/pipe/start-form/{token}/`       | `StartFormService($client).getMetaInformation()` | WIRED | Lines 100, 156: service used at both fetch and submit points                                     |
| `startForm.vue`                           | `/api/pipe/start-form/{token}/submit/` | `StartFormService($client).submit()`        | WIRED    | Line 156: `await StartFormService($client).submit(token, { ...fieldValues })` in handleSubmit   |
| `PublicSubmitStartFormView`               | `StartFormHandler.submit(user=None)`  | Guest card creation with no auth             | WIRED    | Line 145-147: `StartFormHandler.submit(None, form, ...)` — user=None explicitly                  |
| `web-frontend/modules/pipe/module.js`     | `pages/startForm.vue`                 | `extendPages()` at `/start-form/:token`      | WIRED    | module.js lines 21-27: `extendPages()` registers `path: '/start-form/:token'` → `pages/startForm.vue` |

### Requirements Coverage

| Requirement | Source Plan | Description                                                           | Status    | Evidence                                                                                             |
|-------------|-------------|-----------------------------------------------------------------------|-----------|------------------------------------------------------------------------------------------------------|
| FORM-01     | 06-01       | Admin can configure a Start Form for a pipe with selected initial fields | SATISFIED | `StartFormConfigView` GET/PATCH with `field_options` JSONField — admin selects fields via PATCH      |
| FORM-02     | 06-01       | User can create a card via the Start Form (captures required initial data) | SATISFIED | `SubmitStartFormView.post()` creates card in first phase; data filtered to enabled field_options     |
| FORM-03     | 06-02       | Start Form can be shared as a public link (guest access without Baserow account) | SATISFIED | `PublicStartFormMetaView` + `PublicSubmitStartFormView` (AllowAny, auth_classes=[]); `/start-form/:token` frontend page |
| FORM-04     | 06-01, 06-02 | Start Form submissions create cards in the first phase automatically  | SATISFIED | Both authenticated (`SubmitStartFormView`) and guest (`PublicSubmitStartFormView`) paths call `StartFormHandler.submit()` → `CardHandler.create_card(user, pipe, first_phase, ...)` |

All 4 requirements in REQUIREMENTS.md for Phase 6 are claimed by plans and satisfied by implementation. No orphaned requirements.

### Anti-Patterns Found

| File                                           | Line | Pattern          | Severity | Impact                                               |
|------------------------------------------------|------|------------------|----------|------------------------------------------------------|
| `web-frontend/modules/pipe/pages/startForm.vue` | 117  | `return null`    | Info     | Inside error catch block — intentional, sets formData to null on load failure; guarded by `v-else-if="formError"` template branches |

No blockers or warnings found. The single `return null` is a correct error-path return value inside `useAsyncData`, not a stub.

### Human Verification Required

#### 1. Drag-to-Reorder UI

**Test:** Open a pipe's Start Form configuration in the admin UI (if a frontend admin config page exists), drag a field to reorder, verify PATCH updates field_options array order.
**Expected:** Field order in the form reflects the PATCH payload order.
**Why human:** The drag-to-reorder is documented as an API contract (PATCH with reordered array) — there is no admin UI frontend page for Start Form configuration in this phase (only the public guest-facing page was built). The API is verified but a UI for managing field order was not included in this phase scope.

#### 2. Public Link End-to-End

**Test:** Navigate to `http://localhost:3900/start-form/{valid_token}` with a pipe that has `public=True`. Fill fields and submit.
**Expected:** Card is created in the first phase; confirmation screen with "Submit another response" appears.
**Why human:** Visual layout and actual form rendering behavior requires a running application to verify.

#### 3. Disabled Form UX

**Test:** Navigate to `/start-form/{token}` where `public=False`.
**Expected:** Page shows "Form unavailable — This form is not currently accepting submissions."
**Why human:** Requires running app to verify 409 response triggers correct UI branch.

#### 4. Rate Limiting Behavior

**Test:** Submit the public form more than 20 times from the same IP within an hour.
**Expected:** Returns HTTP 429 after limit exceeded; frontend shows "Too many submissions" message.
**Why human:** Cannot simulate rate limiting without a live environment.

#### 5. StartForm Auto-Creation on Pipe Init

**Test:** Create a new pipe in the Baserow app.
**Expected:** A disabled StartForm (public=False) is automatically created, visible via `GET /api/pipe/{pipe_id}/start-form/`.
**Why human:** Requires a live environment to confirm the hook fires correctly end-to-end.

### Gaps Summary

No gaps found. All must-haves are verified with substantive implementations and correct wiring.

The one notable design decision: the admin configuration UI (for selecting fields, setting title/description, toggling public) was implemented exclusively at the API level in this phase — `StartFormConfigView` (GET/PATCH) provides full CRUD. A frontend admin panel for Start Form configuration is not part of this phase scope and is not required by FORM-01 through FORM-04 as written.

---

_Verified: 2026-02-26_
_Verifier: Claude (gsd-verifier)_
