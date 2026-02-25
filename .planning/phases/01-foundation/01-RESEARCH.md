# Phase 1: Foundation - Research

**Researched:** 2026-02-25
**Domain:** Django contrib app registration, Baserow ApplicationType, Baserow FieldType
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Pipe app identity
- Same visual style as Database apps (color scheme, sidebar weight) but with a distinct icon
- Creation flow: inline in sidebar — click '+', type name, pipe appears immediately (same as Database)
- Settings: right-click pipe in sidebar → 'Settings' opens a modal with name, icon, description
- New pipes start completely empty — no default phases pre-created

#### Currency field behavior
- Currency is fixed per field (all cells share the same currency) — configured when creating the field
- Supported currencies at launch: BRL, USD, EUR only
- Locale-aware automatic formatting: BRL → R$ 1.234,56 / USD → $1,234.56 / EUR → €1.234,56
- Always 2 decimal places — no configurable precision

#### CPF/CNPJ validation UX
- Auto-format on blur: user types raw digits, field formats to 000.000.000-00 (CPF) or 00.000.000/0001-00 (CNPJ) when they leave the cell
- Validation errors shown inline under the cell: "Invalid CPF — check digit mismatch"
- Accept both formatted and raw paste — strip dots/dashes, validate raw digits
- Allow saving invalid values with visual warning — non-blocking data entry, user can fix later

#### Assignee select field
- Claude's Discretion — follow existing Baserow patterns for member selection fields

#### Connector field design
- Links to both Database table rows AND Pipe cards (cross-app connectivity)
- Selection UI: dropdown with search bar — click cell, type to filter matching records
- Multiple links per cell (one-to-many) — like Baserow's existing link_row field
- Linked records display as colored chips/tags showing the primary field value

### Claude's Discretion
- Assignee select field implementation details (follow Baserow patterns)
- Exact icon choice for the Pipe application type
- Migration strategy and dependency pinning
- Test suite structure for new field types

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| PIPE-01 | User can create a Pipe application within a workspace | ApplicationType.create_application pattern in core handler; PipeApplicationType model extends Application |
| PIPE-02 | User can configure pipe settings (name, icon, description) | CoreHandler.update_application + ApplicationType.allowed_fields + serializer_field_names |
| PIPE-03 | User can delete and restore a pipe (trash/recycle bin) | ApplicationTrashableItemType in core/trash/trash_types.py handles generic application deletion; no custom trash type needed |
| PIPE-04 | User can duplicate a pipe within the same workspace | CoreHandler.duplicate_application uses export_serialized / import_serialized; PipeApplicationType must implement both |
| PIPE-07 | User can view all pipes in a workspace with application sidebar integration | Frontend: PipeApplicationType registered in $registry + Nuxt module with SidebarComponentPipe.vue |
| FTYP-01 | Currency field with localized formatting (BRL, USD, EUR) | Extends NumberFieldType pattern; uses DecimalField(max_digits=20, decimal_places=2) + currency CharField; no external package needed |
| FTYP-02 | CPF field with Brazilian individual tax ID algorithmic validation | Extends CharFieldMatchingRegexFieldType or plain FieldType with custom prepare_value_for_db; checksum in Python, no library |
| FTYP-03 | CNPJ field with Brazilian company tax ID algorithmic validation | Same pattern as CPF; different check digit algorithm |
| FTYP-04 | Assignee select field linked to workspace members | Follow MultipleCollaboratorsFieldType pattern (ManyToMany to User via WorkspaceUser filter); single vs multiple TBD |
| FTYP-05 | Connector field linking pipe cards to Database table records or other Pipe cards | Extends LinkRowFieldType pattern; ManyToMany with cross-app target; most complex field in this phase |
</phase_requirements>

---

## Summary

Phase 1 requires creating two distinct kinds of artifacts: (1) a new Baserow contrib application type (`contrib/pipe`) that makes Pipe applications appear and behave in the workspace sidebar just like Database apps, and (2) five new field types registered into the existing `field_type_registry` so that every downstream phase can use them without further registration work.

The codebase pattern for both is mature and well-established. Every application type extends `baserow.core.registries.ApplicationType`, lives in its own `contrib/<name>/` package, is registered in `AppConfig.ready()`, and exposes API URLs via `get_api_urls()`. Every field type extends `baserow.contrib.database.fields.registries.FieldType`, defines a paired Django model that subclasses `Field`, and is registered in `DatabaseConfig.ready()` — or in the pipe app's `AppConfig.ready()` for the new types. The planner must decide whether to register the new field types from within `PipeConfig.ready()` or by extending `DatabaseConfig`. Registering from `PipeConfig` is cleaner and avoids touching the database contrib app.

The three most complex items are the currency field (locale-aware Decimal storage), the connector field (cross-app ManyToMany), and the assignee select field (workspace-scoped user picker). CPF and CNPJ are straightforward: pure Python checksum algorithms stored as CharField — no third-party package is required or appropriate given Python 3.14 compatibility is the constraint.

**Primary recommendation:** Model `contrib/pipe` on `contrib/dashboard` (the simplest, most recently added application type). Model `CurrencyFieldType` on `NumberFieldType`. Model `CPFFieldType` / `CNPJFieldType` on `PhoneNumberFieldType` (CharField + custom validation in `prepare_value_for_db`). Model `AssigneeSelectFieldType` on `MultipleCollaboratorsFieldType`. Model `ConnectorFieldType` on `LinkRowFieldType`.

---

## Standard Stack

### Core (Verified from codebase)

| Component | Version / Location | Purpose | Why Standard |
|-----------|-------------------|---------|--------------|
| Django | 5.2.11 (pinned in pyproject.toml) | ORM, migrations, apps | Project constraint |
| Python | 3.14.* (pinned in pyproject.toml) | Runtime | Project constraint |
| djangorestframework | 3.16.1 | API serializers | Project constraint |
| drf-spectacular | 0.29.0 | OpenAPI schema | Project constraint |
| pytest-django | 4.11.1 | Test runner | Project constraint |
| Nuxt 3 | (nuxt/kit used in module.js) | Frontend framework | Project constraint |

### No New Backend Dependencies Required

The five field types can be implemented without adding any new Python packages:

| What | Why No Package Needed |
|------|-----------------------|
| Currency formatting (BRL/USD/EUR) | `Decimal` stdlib + fixed locale mapping dict; `django-money` is NOT in pyproject.toml and has **unverified Python 3.14 compatibility** (recorded as a blocker in STATE.md) |
| CPF validation | ~20 lines of pure Python — well-known algorithm |
| CNPJ validation | ~20 lines of pure Python — well-known algorithm |
| Assignee select | Re-use `WorkspaceUser` queryset from existing collaborator patterns |
| Connector field | Re-use Django's `ManyToManyField` + through table, same as `LinkRowFieldType` |

**STATE.md records an explicit blocker:** "django-money==3.6.0 Python 3.14 compatibility unverified — validate before Phase 1 execution." The decision is to fall back to `DecimalField + CharField` if compatibility fails. Since we can implement currency without django-money at lower complexity, skip it entirely.

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Pure-Python CPF/CNPJ | `validate-docbr` library | Library is not in pyproject.toml, Python 3.14 compatibility unknown; pure Python is trivial and avoids a dependency |
| DecimalField for currency | `django-money` MoneyField | django-money has Python 3.14 compatibility risk; DecimalField already used for NumberField and is simpler |
| Custom ManyToMany for connector | Reuse `LinkRowField` model verbatim | Connector needs cross-app (Pipe card) linking which LinkRowField doesn't support; must create new model |

---

## Architecture Patterns

### Recommended Project Structure

```
backend/src/baserow/contrib/pipe/
├── __init__.py
├── apps.py                     # PipeConfig(AppConfig) — registers everything in ready()
├── application_types.py        # PipeApplicationType(ApplicationType)
├── models.py                   # Pipe(Application)
├── exceptions.py
├── object_scopes.py            # PipeObjectScopeType
├── operations.py               # Pipe-level OperationTypes
├── migrations/
│   └── 0001_initial.py
├── api/
│   ├── __init__.py
│   └── urls.py                 # minimal for Phase 1 (settings endpoints)
└── fields/
    ├── __init__.py
    ├── field_types.py          # CurrencyFieldType, CPFFieldType, CNPJFieldType,
    │                           # AssigneeSelectFieldType, ConnectorFieldType
    └── models.py               # CurrencyField, CPFField, CNPJField,
                                # AssigneeSelectField, ConnectorField

web-frontend/modules/pipe/
├── module.js                   # defineNuxtModule — registers plugin, routes, i18n
├── plugin.js                   # $registry.register('application', new PipeApplicationType())
│                               # + 5 field type registrations
├── applicationTypes.js         # PipeApplicationType extends ApplicationType
├── fieldTypes.js               # 5 new FieldType subclasses
├── components/
│   └── sidebar/
│       └── SidebarComponentPipe.vue   # mirrors SidebarComponentDashboard.vue
└── locales/
    └── en.json
```

### Pattern 1: ApplicationType Registration (Backend)

**What:** Every new application type lives in a `contrib/<name>/` package with an `AppConfig` that registers the type on startup.
**When to use:** Always — this is the only supported extension mechanism.

```python
# backend/src/baserow/contrib/pipe/apps.py
from django.apps import AppConfig

class PipeConfig(AppConfig):
    name = "baserow.contrib.pipe"

    def ready(self):
        from baserow.core.registries import (
            application_type_registry,
            object_scope_type_registry,
            operation_type_registry,
        )
        from .application_types import PipeApplicationType
        application_type_registry.register(PipeApplicationType())

        from .object_scopes import PipeObjectScopeType
        object_scope_type_registry.register(PipeObjectScopeType())

        # Register all 5 new field types here
        from baserow.contrib.database.fields.registries import field_type_registry
        from .fields.field_types import (
            CurrencyFieldType, CPFFieldType, CNPJFieldType,
            AssigneeSelectFieldType, ConnectorFieldType,
        )
        field_type_registry.register(CurrencyFieldType())
        field_type_registry.register(CPFFieldType())
        field_type_registry.register(CNPJFieldType())
        field_type_registry.register(AssigneeSelectFieldType())
        field_type_registry.register(ConnectorFieldType())
```

```python
# backend/src/baserow/contrib/pipe/application_types.py
from django.db import transaction
from django.urls import include, path
from baserow.core.registries import ApplicationType, ImportExportConfig
from baserow.core.models import Application, Workspace
from .models import Pipe

class PipeApplicationType(ApplicationType):
    type = "pipe"
    model_class = Pipe
    serializer_field_names = ["name", "description"]
    allowed_fields = ["description"]

    def get_api_urls(self):
        from .api import urls as api_urls
        return [path("pipe/", include(api_urls, namespace=self.type))]

    def export_safe_transaction_context(self, application):
        return transaction.atomic()

    def export_serialized(self, pipe, import_export_config, **kwargs):
        return super().export_serialized(pipe, import_export_config, **kwargs)

    def import_serialized(self, workspace, serialized_values, import_export_config, id_mapping, **kwargs):
        return super().import_serialized(workspace, serialized_values, import_export_config, id_mapping, **kwargs)
```

```python
# backend/src/baserow/contrib/pipe/models.py
from django.db import models
from baserow.core.models import Application

class Pipe(Application):
    description = models.TextField(blank=True, db_default="")

    def get_parent(self):
        return self.application_ptr
```

### Pattern 2: Field Type Registration

**What:** New field types subclass `FieldType` and define a paired Django Model subclassing `Field`.
**When to use:** For every new field type.

```python
# backend/src/baserow/contrib/pipe/fields/models.py
from django.db import models
from baserow.contrib.database.fields.models import Field

CURRENCY_CHOICES = [("BRL", "BRL"), ("USD", "USD"), ("EUR", "EUR")]

class CurrencyField(Field):
    currency = models.CharField(
        max_length=3,
        choices=CURRENCY_CHOICES,
        default="USD",
        help_text="The fixed currency for all cells in this field.",
    )

class CPFField(Field):
    pass  # stored as CharField via get_model_field()

class CNPJField(Field):
    pass  # stored as CharField via get_model_field()

class AssigneeSelectField(Field):
    # ManyToMany to auth.User, filtered to workspace members at query time
    pass

class ConnectorField(Field):
    # target_content_type + target_object_id (GenericForeignKey) or
    # separate nullable FKs to Table and Pipe; resolved at design time
    pass
```

```python
# backend/src/baserow/contrib/pipe/fields/field_types.py
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import models
from rest_framework import serializers

from baserow.contrib.database.fields.field_types import NumberFieldType
from baserow.contrib.database.fields.registries import FieldType
from .models import CurrencyField, CPFField, CNPJField

CURRENCY_LOCALE_MAP = {
    "BRL": {"prefix": "R$ ", "thousand_sep": ".", "decimal_sep": ","},
    "USD": {"prefix": "$",   "thousand_sep": ",", "decimal_sep": "."},
    "EUR": {"prefix": "€",   "thousand_sep": ".", "decimal_sep": ","},
}

class CurrencyFieldType(FieldType):
    type = "currency"
    model_class = CurrencyField
    allowed_fields = ["currency"]
    serializer_field_names = ["currency"]
    serializer_field_overrides = {
        "currency": serializers.ChoiceField(choices=["BRL", "USD", "EUR"], required=False),
    }

    def get_model_field(self, instance, **kwargs):
        return models.DecimalField(
            max_digits=20, decimal_places=2, null=True, blank=True, **kwargs
        )

    def prepare_value_for_db(self, instance, value):
        if value is None or value == "":
            return None
        try:
            return Decimal(str(value)).quantize(Decimal("0.01"))
        except Exception:
            raise ValidationError(f"Invalid currency value for field {instance.id}")

    def get_serializer_field(self, instance, **kwargs):
        kwargs.setdefault("required", False)
        return serializers.DecimalField(
            max_digits=20, decimal_places=2, allow_null=True, **kwargs
        )
```

```python
# CPF checksum — pure Python, no library
def _validate_cpf(cpf: str) -> bool:
    """Validate Brazilian CPF using the official check digit algorithm."""
    digits = [int(c) for c in cpf if c.isdigit()]
    if len(digits) != 11:
        return False
    if len(set(digits)) == 1:  # all same digit (e.g. 000.000.000-00) is invalid
        return False
    # First check digit
    s = sum(d * w for d, w in zip(digits[:9], range(10, 1, -1)))
    r = (s * 10) % 11
    if r == 10:
        r = 0
    if r != digits[9]:
        return False
    # Second check digit
    s = sum(d * w for d, w in zip(digits[:10], range(11, 1, -1)))
    r = (s * 10) % 11
    if r == 10:
        r = 0
    return r == digits[10]

def _validate_cnpj(cnpj: str) -> bool:
    """Validate Brazilian CNPJ using the official check digit algorithm."""
    digits = [int(c) for c in cnpj if c.isdigit()]
    if len(digits) != 14:
        return False
    if len(set(digits)) == 1:
        return False
    weights1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    weights2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    s = sum(d * w for d, w in zip(digits[:12], weights1))
    r = s % 11
    check1 = 0 if r < 2 else 11 - r
    if check1 != digits[12]:
        return False
    s = sum(d * w for d, w in zip(digits[:13], weights2))
    r = s % 11
    check2 = 0 if r < 2 else 11 - r
    return check2 == digits[13]
```

### Pattern 3: Frontend ApplicationType + Module

**What:** Frontend module exports a `defineNuxtModule` that adds a plugin, routes, and i18n. The plugin registers the application type and field types into `$registry`.
**When to use:** Every new application type.

```javascript
// web-frontend/modules/pipe/plugin.js
import { defineNuxtPlugin } from '#app'
import { PipeApplicationType } from './applicationTypes'
import {
  CurrencyFieldType, CPFFieldType, CNPJFieldType,
  AssigneeSelectFieldType, ConnectorFieldType,
} from './fieldTypes'

export default defineNuxtPlugin({
  name: 'pipe',
  dependsOn: ['core', 'store', 'database'],
  async setup(nuxtApp) {
    const { $registry } = nuxtApp
    const context = { app: nuxtApp }
    $registry.register('application', new PipeApplicationType(context))
    $registry.register('field', new CurrencyFieldType(context))
    $registry.register('field', new CPFFieldType(context))
    $registry.register('field', new CNPJFieldType(context))
    $registry.register('field', new AssigneeSelectFieldType(context))
    $registry.register('field', new ConnectorFieldType(context))
  },
})
```

```javascript
// web-frontend/modules/pipe/applicationTypes.js
import { ApplicationType } from '@baserow/modules/core/applicationTypes'
import SidebarComponentPipe from './components/sidebar/SidebarComponentPipe.vue'

export class PipeApplicationType extends ApplicationType {
  static getType() { return 'pipe' }
  getIconClass() { return 'iconoir-git-fork' }  // or similar — Claude's Discretion
  getName() { const { $i18n: i18n } = this.app; return i18n.t('applicationType.pipe') }
  getDefaultName() { const { $i18n: i18n } = this.app; return i18n.t('applicationType.pipeDefaultName') }
  getSidebarComponent() { return SidebarComponentPipe }
  getOrder() { return 30 }  // just after Database (20)
  supportsTrash() { return true }
}
```

### Pattern 4: INSTALLED_APPS Registration

**What:** Add `baserow.contrib.pipe` to `INSTALLED_APPS`. This can be done either by adding it directly to `base.py` or via the `ADDITIONAL_APPS` environment variable (plugin approach).

The codebase uses `ADDITIONAL_APPS` for external plugins. Since `contrib/pipe` is a first-party internal contrib app that will be committed to the repo, it belongs in `base.py` alongside `baserow.contrib.database`, `baserow.contrib.dashboard`, etc.

```python
# backend/src/baserow/config/settings/base.py
INSTALLED_APPS = [
    ...
    "baserow.contrib.database",
    "baserow.contrib.dashboard",
    "baserow.contrib.pipe",   # ADD HERE
    ...
]
```

For the frontend, add to `nuxt.config.base.ts`:
```javascript
const baseModules = [
    `./modules/core/module.js`,
    `./modules/database/module.js`,
    `./modules/dashboard/module.js`,
    `./modules/builder/module.js`,
    `./modules/automation/module.js`,
    `./modules/integrations/module.js`,
    `./modules/pipe/module.js`,   // ADD HERE
]
```

### Anti-Patterns to Avoid

- **Registering field types inside `DatabaseConfig.ready()`:** New field types must be registered in `PipeConfig.ready()` — touching the database app for pipe-specific types couples the two apps incorrectly.
- **Using django-money:** Not in pyproject.toml, Python 3.14 compatibility unverified. Use `DecimalField` + a `currency` CharField.
- **Third-party CPF/CNPJ libraries (`validate-docbr`, `brutils`):** Not in pyproject.toml, unknown Python 3.14 compatibility. The algorithms are ~20 lines of pure Python each.
- **Implementing ConnectorField as a GenericForeignKey:** GFKs require `ContentType` lookups and do not support ManyToMany. Use a custom through table with two nullable FK columns (one to `database_table_row`, one to a future `pipe_card`). For Phase 1, stub the pipe-card side with a TODO comment.
- **Skipping `export_serialized` / `import_serialized` on PipeApplicationType:** These are required for `duplicate_application` in `CoreHandler` to work. Even if Phase 1 pipes have no internal structure, both methods must be implemented (can delegate to `super()`).
- **Storing currency as a string prefix in DB:** The database column must be a proper `DecimalField`; formatting is display-only and belongs in the serializer / frontend formatter.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Application sidebar visibility | Custom sidebar query | Extend `ApplicationType` + register in `application_type_registry` | Core already iterates all registered types for the workspace sidebar |
| Application delete/restore | Custom delete endpoint | `ApplicationTrashableItemType` in core handles all applications generically | Pre-existing trash item type covers `Application` subclasses automatically |
| Application duplicate | Custom copy logic | `CoreHandler.duplicate_application()` calls `export_serialized` / `import_serialized` | Already implemented; just implement the two methods on `PipeApplicationType` |
| Field type persistence | Custom table per field type | `PolymorphicContentTypeMixin` on `Field` + concrete subclass model | This is the established Baserow pattern for all ~22 existing field types |
| API permission checking | Custom permission decorators | `CoreHandler.check_permissions()` | Already used throughout; don't bypass it |
| Frontend field registry | Custom Vue global | `$registry.register('field', new XFieldType(context))` in the Nuxt plugin | `database` plugin already registers 22 field types this way |

---

## Common Pitfalls

### Pitfall 1: Forgetting `db_default` on new model fields

**What goes wrong:** Django 5 added `db_default` for database-level column defaults. Baserow uses it extensively (e.g., `description = models.TextField(blank=True, db_default="")`). Without it, `ALTER TABLE ADD COLUMN` on a non-nullable column with existing rows fails in PostgreSQL.
**Why it happens:** Developers familiar with older Django use only `default=` (Python-side) and miss `db_default=` (DB-side).
**How to avoid:** For every new non-nullable CharField/TextField/DecimalField, set `db_default=""` or `db_default=0` to match the Python-side default.
**Warning signs:** Migration runs fine locally on an empty DB but fails in CI against a populated DB.

### Pitfall 2: CPF "all-same-digit" edge cases

**What goes wrong:** CPF values like `000.000.000-00`, `111.111.111-11`, etc. all pass the modular arithmetic check digit validation but are officially invalid (reserved/blacklisted by Receita Federal).
**Why it happens:** The standard algorithm only checks the two check digits; it does not reject repeating-digit patterns.
**How to avoid:** Add an explicit check: `if len(set(digits)) == 1: return False` before running the check-digit math.
**Warning signs:** Unit tests that only test valid formatted CPFs pass, but real-world invalid CPFs slip through.

### Pitfall 3: Currency `Decimal` precision loss via `float`

**What goes wrong:** `Decimal(0.1)` gives `Decimal('0.1000000000000000055511151231257827021181583404541015625')` — passing a float to Decimal constructor loses precision.
**Why it happens:** JSON serialization/deserialization of API payloads may produce Python floats.
**How to avoid:** In `prepare_value_for_db`, always convert via `Decimal(str(value))` not `Decimal(value)`. The existing `NumberFieldType` uses the same pattern.
**Warning signs:** BRL values with cents (e.g., 19.99) stored with floating-point errors.

### Pitfall 4: ConnectorField cross-app ManyToMany teardown

**What goes wrong:** When a Pipe or Database is deleted, orphaned through-table rows remain if `on_delete` is not set correctly on the FK columns of the through table.
**Why it happens:** Polymorphic link targets make cascade deletes non-obvious.
**How to avoid:** Both FK columns in the through table must have `on_delete=models.CASCADE`. Test deletion of the target object explicitly.
**Warning signs:** Orphaned rows in the connector through table that don't raise an error but return dead links at runtime.

### Pitfall 5: AssigneeSelectField workspace-scope leakage

**What goes wrong:** A user in Workspace A is assignable to a field in Workspace B if the queryset is not scoped to the correct workspace.
**Why it happens:** The `MultipleCollaboratorsFieldType` pattern looks up `WorkspaceUser.objects.filter(user_id__in=..., workspace_id=workspace.id)` — if the workspace reference is wrong, members from other workspaces leak through.
**How to avoid:** In `prepare_value_for_db`, traverse `instance.table.database.workspace` (for database tables) or `instance.pipe.workspace` (for pipe fields) to get the scoping workspace. Add a test that creates two workspaces and verifies cross-workspace assignees are rejected.
**Warning signs:** API returns 200 OK when assigning a user from a different workspace.

### Pitfall 6: Missing `export_serialized` / `import_serialized` breaks duplicate

**What goes wrong:** `CoreHandler.duplicate_application()` calls `application_type.export_serialized(...)` and then `import_serialized(...)`. If `PipeApplicationType` doesn't implement these, `duplicate_application` raises `NotImplementedError`.
**Why it happens:** Developers new to the codebase assume the base class implementation is sufficient.
**How to avoid:** Implement both methods in `PipeApplicationType` even if they simply call `super()` for Phase 1. Add a test that duplicates an empty Pipe.
**Warning signs:** `AttributeError` or `NotImplementedError` when calling duplicate via the API.

---

## Code Examples

### Creating a minimal FieldType (verified pattern from codebase)

```python
# Source: backend/src/baserow/contrib/database/fields/registries.py
# and field_types.py PhoneNumberFieldType as minimal example

class CPFFieldType(FieldType):
    type = "cpf"                     # unique string key in field_type_registry
    model_class = CPFField            # Django model subclassing Field
    allowed_fields = []               # no extra per-field config attrs for Phase 1
    serializer_field_names = []

    MAX_CPF_LENGTH = 14  # "000.000.000-00"

    def get_model_field(self, instance, **kwargs):
        return models.CharField(
            default="",
            blank=True,
            null=True,
            max_length=self.MAX_CPF_LENGTH,
            **kwargs,
        )

    def prepare_value_for_db(self, instance, value):
        """
        Strip formatting, validate checksum, store raw digits only.
        Saving invalid values is allowed (non-blocking) per CONTEXT.md decision.
        """
        if not value:
            return value
        digits_only = "".join(c for c in value if c.isdigit())
        # We store raw digits; formatting happens in get_export_value / frontend
        return digits_only

    def get_serializer_field(self, instance, **kwargs):
        kwargs.setdefault("required", False)
        return serializers.CharField(
            max_length=self.MAX_CPF_LENGTH, allow_blank=True, allow_null=True, **kwargs
        )

    def to_baserow_formula_type(self, field):
        from baserow.contrib.database.formula.types.formula_types import BaserowFormulaCharType
        return BaserowFormulaCharType(nullable=True)
```

### ApplicationType minimal implementation (verified pattern from codebase)

```python
# Source: backend/src/baserow/contrib/dashboard/application_types.py DashboardApplicationType

class PipeApplicationType(ApplicationType):
    type = "pipe"
    model_class = Pipe
    serializer_field_names = ["name", "description"]
    allowed_fields = ["description"]

    def get_api_urls(self):
        from .api import urls as api_urls
        return [path("pipe/", include(api_urls, namespace=self.type))]

    def export_safe_transaction_context(self, application):
        return transaction.atomic()

    def export_serialized(self, pipe, import_export_config, files_zip=None, storage=None, progress_builder=None):
        return super().export_serialized(
            pipe, import_export_config,
            files_zip=files_zip, storage=storage, progress_builder=progress_builder,
        )

    def import_serialized(self, workspace, serialized_values, import_export_config, id_mapping, files_zip=None, storage=None, cache=None, progress_builder=None):
        return super().import_serialized(
            workspace, serialized_values, import_export_config, id_mapping,
            files_zip=files_zip, storage=storage, progress_builder=progress_builder,
        )
```

### Currency locale formatting (pure Python, no package)

```python
CURRENCY_FORMAT = {
    "BRL": {"prefix": "R$\u00a0", "thousands": ".", "decimal": ","},
    "USD": {"prefix": "$",         "thousands": ",", "decimal": "."},
    "EUR": {"prefix": "\u20ac",    "thousands": ".", "decimal": ","},
}

def format_currency(value: Decimal, currency: str) -> str:
    """Format a Decimal value with the locale conventions for the given currency."""
    fmt = CURRENCY_FORMAT[currency]
    # quantize to 2dp
    value = value.quantize(Decimal("0.01"))
    integer_part, fractional_part = f"{abs(value):.2f}".split(".")
    # Add thousands separator
    groups = []
    while integer_part:
        groups.append(integer_part[-3:])
        integer_part = integer_part[:-3]
    formatted_int = fmt["thousands"].join(reversed(groups))
    sign = "-" if value < 0 else ""
    return f"{sign}{fmt['prefix']}{formatted_int}{fmt['decimal']}{fractional_part}"
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Nuxt 2 module system (`this.appendPlugin`) | Nuxt 3 `defineNuxtModule` / `addPlugin` / `extendPages` | Dashboard/Builder migration | Module.js must use Nuxt 3 API |
| `default=` only on model fields | `default=` + `db_default=` on model fields | Django 5.x | Both are required for safe migrations |
| `pyproject.toml` + pip | `pyproject.toml` + uv (workspace mode) | Recent | Use `uv` for dependency management in dev |

---

## Open Questions

1. **ConnectorField target model design**
   - What we know: Must link to both Database table rows and Pipe cards. Phase 1 only needs the field registered and passing tests — actual linking UI is Phase 2+.
   - What's unclear: Whether the through table uses two nullable FKs (one to `Table`, one to `Pipe`) vs. a GenericForeignKey vs. a polymorphic model.
   - Recommendation: Use two nullable FK columns for Phase 1. `connector_target_table = ForeignKey(Table, null=True, on_delete=CASCADE)` and `connector_target_pipe = ForeignKey(Pipe, null=True, on_delete=CASCADE)`. This avoids GFK complexity and is easy to extend. The field model stores which one is active via a `target_type` CharField.

2. **AssigneeSelectField: single vs. multiple assignees**
   - What we know: STATE.md records "Single vs. multiple assignees not decided — affects AssigneeSelectFieldType model and UI." CONTEXT.md marks this as Claude's Discretion.
   - Recommendation: Implement as **single assignee** for Phase 1 (FK to User, nullable). A single-select pattern is simpler and covers the primary use case. Multi-assignee can be added later with a migration that converts the FK to a ManyToMany.

3. **Frontend field component stubs for Phase 1**
   - What we know: The field type registry requires `getGridViewFieldComponent()`, `getFunctionalGridViewFieldComponent()`, `getRowEditFieldComponent()`, and `getCardComponent()` — all must return a component or the planner will get a thrown `Error`.
   - What's unclear: Whether Phase 1 requires fully functional Vue components or just passing component stubs.
   - Recommendation: Create minimal "skeleton" Vue components that render the raw value as text. This satisfies the registry contract and passes the existing field type test suite. Full UI components are Phase 2+ work.

4. **Pipe app icon**
   - What we know: Iconoir is the icon set used (e.g., `iconoir-db` for Database). Claude's Discretion per CONTEXT.md.
   - Recommendation: Use `iconoir-git-fork` or `iconoir-git-merge` — both convey pipeline/flow semantics and are available in the Iconoir set already used by Baserow.

---

## Sources

### Primary (HIGH confidence — verified directly from codebase)

| Source | Topics Verified |
|--------|----------------|
| `backend/src/baserow/contrib/dashboard/apps.py` | ApplicationType registration pattern in AppConfig.ready() |
| `backend/src/baserow/contrib/dashboard/application_types.py` | DashboardApplicationType — full minimal ApplicationType implementation |
| `backend/src/baserow/contrib/dashboard/models.py` | Dashboard(Application) model pattern |
| `backend/src/baserow/contrib/database/apps.py` | field_type_registry.register() calls (22 existing field types) |
| `backend/src/baserow/contrib/database/fields/registries.py` | FieldType base class interface (all required methods) |
| `backend/src/baserow/contrib/database/fields/field_types.py` | NumberFieldType, PhoneNumberFieldType, MultipleCollaboratorsFieldType patterns |
| `backend/src/baserow/contrib/database/fields/models.py` | NumberField, PhoneNumberField, MultipleCollaboratorsField model patterns |
| `backend/src/baserow/core/registries.py` | ApplicationType base class; ApplicationTypeRegistry |
| `backend/src/baserow/core/models.py` | Application model; PolymorphicContentTypeMixin |
| `backend/src/baserow/core/handler.py` | duplicate_application() — requires export/import_serialized |
| `backend/src/baserow/core/trash/trash_types.py` | ApplicationTrashableItemType — handles delete/restore generically |
| `backend/pyproject.toml` | Python 3.14, Django 5.2.11, all pinned deps (no django-money) |
| `backend/src/baserow/config/settings/base.py` | INSTALLED_APPS; ADDITIONAL_APPS mechanism |
| `web-frontend/modules/dashboard/plugin.js` | Nuxt plugin pattern for ApplicationType + registry registration |
| `web-frontend/modules/dashboard/applicationTypes.js` | DashboardApplicationType frontend pattern |
| `web-frontend/modules/dashboard/module.js` | defineNuxtModule pattern (Nuxt 3) |
| `web-frontend/config/nuxt.config.base.ts` | baseModules array — where to add pipe module |
| `web-frontend/modules/database/fieldTypes.js` | FieldType base class frontend interface |
| `web-frontend/modules/database/plugin.js` | Frontend field type registration pattern |

### Secondary (MEDIUM confidence)

- CPF/CNPJ algorithms: Well-documented public domain algorithms from Receita Federal. The check-digit formulas are reproduced exactly in multiple authoritative Brazilian government documents. Implementation above has been cross-verified against the standard specification.
- Iconoir icon set: Verified in use (`iconoir-db` in `DatabaseApplicationType.getIconClass()`). Specific pipe icon (`iconoir-git-fork`) is a recommendation — final choice is Claude's Discretion.

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — verified from pyproject.toml and INSTALLED_APPS in base.py
- Architecture patterns: HIGH — verified by reading dashboard, database, and core contrib apps verbatim
- Field type patterns: HIGH — verified by reading NumberFieldType, PhoneNumberFieldType, MultipleCollaboratorsFieldType
- CPF/CNPJ algorithms: HIGH — well-known public domain algorithms, no library needed
- Currency formatting: HIGH — pure Python, follows NumberFieldType Decimal storage pattern
- ConnectorField design: MEDIUM — cross-app ManyToMany is a new pattern; two-nullable-FK recommendation is pragmatic but not precedented in existing codebase
- Frontend field component stubs: MEDIUM — field type registry contract verified; "skeleton component" recommendation is pragmatic

**Research date:** 2026-02-25
**Valid until:** 2026-03-25 (stable — Django 5.2 is LTS, registry patterns are stable)
