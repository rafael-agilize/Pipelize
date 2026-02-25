---
phase: 01-foundation
plan: 01
subsystem: api
tags: [django, nuxt, baserow, application-type, registry, migrations]

# Dependency graph
requires: []
provides:
  - "baserow.contrib.pipe Django app package with PipeApplicationType registered in application_type_registry"
  - "Pipe(Application) Django model with description field and initial migration"
  - "PipeObjectScopeType for permission checking"
  - "Pipe CRUD operation types (List, Create, Read, Update, Delete)"
  - "Frontend pipe Nuxt module with PipeApplicationType registered in $registry"
  - "SidebarComponentPipe.vue sidebar component"
affects:
  - "02-models"
  - "03-api"
  - "04-frontend"
  - "All subsequent phases that add to the pipe package"

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "ApplicationType pattern: extend ApplicationType, implement export/import_serialized calling super()"
    - "AppConfig.ready() pattern: register types inside ready() using local imports to avoid circular imports"
    - "ObjectScopeType pattern: get_parent_scope returns application scope, filter_for_scope_type handles workspace/application/self"
    - "Nuxt module pattern: defineNuxtModule with i18n:registerModule hook for locale registration"
    - "Frontend ApplicationType pattern: static getType(), getSidebarComponent(), supportsTrash(), getOrder()"

key-files:
  created:
    - "backend/src/baserow/contrib/pipe/__init__.py"
    - "backend/src/baserow/contrib/pipe/apps.py"
    - "backend/src/baserow/contrib/pipe/models.py"
    - "backend/src/baserow/contrib/pipe/application_types.py"
    - "backend/src/baserow/contrib/pipe/exceptions.py"
    - "backend/src/baserow/contrib/pipe/object_scopes.py"
    - "backend/src/baserow/contrib/pipe/operations.py"
    - "backend/src/baserow/contrib/pipe/types.py"
    - "backend/src/baserow/contrib/pipe/api/__init__.py"
    - "backend/src/baserow/contrib/pipe/api/urls.py"
    - "backend/src/baserow/contrib/pipe/fields/__init__.py"
    - "backend/src/baserow/contrib/pipe/fields/models.py"
    - "backend/src/baserow/contrib/pipe/fields/field_types.py"
    - "backend/src/baserow/contrib/pipe/migrations/__init__.py"
    - "backend/src/baserow/contrib/pipe/migrations/0001_initial.py"
    - "web-frontend/modules/pipe/module.js"
    - "web-frontend/modules/pipe/plugin.js"
    - "web-frontend/modules/pipe/applicationTypes.js"
    - "web-frontend/modules/pipe/components/sidebar/SidebarComponentPipe.vue"
    - "web-frontend/modules/pipe/locales/en.json"
  modified:
    - "backend/src/baserow/config/settings/base.py - added baserow.contrib.pipe to INSTALLED_APPS"
    - "web-frontend/config/nuxt.config.base.ts - added pipe/module.js to baseModules"

key-decisions:
  - "Pipe model extends Application (same pattern as Dashboard) with only description field — no phases/cards until later plans"
  - "export_serialized and import_serialized call super() for correct duplicate_application() support"
  - "SidebarComponentPipe uses SidebarApplication base component — no custom route navigation yet (no pipe views in Phase 1)"
  - "getOrder() returns 30 placing Pipe after Database (20) and before Dashboard (80)"
  - "iconoir-git-fork chosen as icon to convey pipeline/flow semantics"

patterns-established:
  - "Pattern: All new Baserow application types must implement export_serialized/import_serialized calling super() to support duplication"
  - "Pattern: operation types defined in operations.py and registered in apps.py ready() — not inline"
  - "Pattern: Frontend modules use locales via i18n:registerModule hook with shared locales config"

requirements-completed: [PIPE-01, PIPE-02, PIPE-03, PIPE-04, PIPE-07]

# Metrics
duration: 4min
completed: 2026-02-25
---

# Phase 1 Plan 1: Pipe Application Type Scaffold Summary

**Django contrib/pipe package and Nuxt pipe module registered in Baserow's core application type registries, with Pipe model, migration, and sidebar component**

## Performance

- **Duration:** 4 min
- **Started:** 2026-02-25T21:12:27Z
- **Completed:** 2026-02-25T21:16:19Z
- **Tasks:** 2
- **Files modified:** 22

## Accomplishments
- Full backend `baserow.contrib.pipe` Django app package with PipeApplicationType, Pipe model, migration, object scope, and operation types
- PipeApplicationType implements export/import_serialized (required for duplicate_application() to work)
- Frontend Nuxt pipe module with PipeApplicationType registered in $registry under 'application' key
- SidebarComponentPipe.vue sidebar component following SidebarApplication base component pattern
- `baserow.contrib.pipe` added to INSTALLED_APPS and `pipe/module.js` added to nuxt.config.base.ts

## Task Commits

Each task was committed atomically:

1. **Task 1: Create backend contrib/pipe package with PipeApplicationType** - `6c43feb97` (feat)
2. **Task 2: Create frontend pipe module with PipeApplicationType and sidebar component** - `b7ec87b9b` (feat)

**Plan metadata:** `[pending]` (docs: complete plan)

## Files Created/Modified
- `backend/src/baserow/contrib/pipe/models.py` - Pipe(Application) model with description field and get_parent()
- `backend/src/baserow/contrib/pipe/application_types.py` - PipeApplicationType with full export/import_serialized
- `backend/src/baserow/contrib/pipe/apps.py` - PipeConfig registering application type, object scope, and operation types
- `backend/src/baserow/contrib/pipe/object_scopes.py` - PipeObjectScopeType for permission checking
- `backend/src/baserow/contrib/pipe/operations.py` - CRUD operation types for pipe
- `backend/src/baserow/contrib/pipe/migrations/0001_initial.py` - Creates pipe_pipe table with description TextField
- `backend/src/baserow/config/settings/base.py` - Added "baserow.contrib.pipe" to INSTALLED_APPS
- `web-frontend/modules/pipe/applicationTypes.js` - PipeApplicationType class with iconoir-git-fork, order 30
- `web-frontend/modules/pipe/plugin.js` - Nuxt plugin registering PipeApplicationType
- `web-frontend/modules/pipe/module.js` - Nuxt module with i18n locale registration
- `web-frontend/modules/pipe/components/sidebar/SidebarComponentPipe.vue` - Sidebar component
- `web-frontend/modules/pipe/locales/en.json` - English translations
- `web-frontend/config/nuxt.config.base.ts` - Added pipe/module.js to baseModules

## Decisions Made
- Used `db_default=""` on description TextField (not just `default=""`) to ensure DB-level default for existing rows
- PipeApplicationType does NOT override `select()` to avoid deviating from default sidebar creation flow (no pipe views yet)
- Migration dependency set to core `0113_alter_notification_options_and_more` (latest at time of execution)
- `api/urls.py` uses empty `urlpatterns = []` — actual endpoints are Phase 2+ work

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Backend import verification required `django.setup()` and `BASEROW_OSS_ONLY=1` env var (no premium plugins installed locally) — resolved by using proper Django setup in verification command.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Pipe package foundation complete — Plans 01-02 and 01-03 can add field types to `fields/field_types.py` and register them in `apps.py`
- Backend API endpoints can be added to `api/urls.py` in Phase 2
- No blockers for subsequent foundation plans

---
*Phase: 01-foundation*
*Completed: 2026-02-25*
