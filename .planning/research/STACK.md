# Stack Research

**Domain:** Workflow Engine (Pipes, Phases, Cards, SLAs) on top of Baserow
**Researched:** 2026-02-25
**Confidence:** HIGH (all critical libraries verified via PyPI official pages)

---

## Important: Actual Codebase Stack

The milestone context listed Nuxt 2 / Vue 2 and Django 4.x, but the actual codebase is different. Research was done against what the code actually uses.

| Layer | Actual Version (from pyproject.toml / package.json) |
|-------|------------------------------------------------------|
| Backend | Django 5.2.11, Python 3.14 |
| Frontend | Nuxt 3.20.1, Vue 3.5.25, Vuex 4.1.0 |
| Async | Celery 5.6.2 + django-celery-beat 2.8.1 + celery-redbeat 2.3.3 |
| Database | PostgreSQL with psycopg2-binary 2.9.11 |
| Cache | Redis 6.4.0 + channels-redis 4.3.0 |

All new libraries must be compatible with these versions.

---

## Recommended Stack

### Core Technologies (New Additions Only)

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| django-fsm-2 | 4.1.0 | FSMField for Phase state machine on Card model | Drop-in maintained fork of django-fsm; Django 5.2 compatible (verified); `@transition` decorator enforces valid state changes; prevents direct field manipulation; integrates with Django ORM signals for audit hooks |
| holidays | 0.91 | Brazilian public holiday calendar for SLA business-hour calculations | Most actively maintained Python holiday library; native `BR` locale support with `pt_BR` language; released Feb 2026; no dependencies beyond stdlib |
| validate-docbr | 1.11.1 | CPF and CNPJ validation (digit verification algorithm) | Covers all major Brazilian documents in one package; generate, validate, and format; zero dependencies; June 2025 release; preferred over pycpfcnpj (less active) |
| django-money | 3.6.0 | MoneyField for Currency field type (amount + ISO currency code in two DB columns) | Native DRF serialization support; locale-aware template formatting; Django 5.x compatible; Jan 2026 release; stores value + currency separately so multi-currency is first-class |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| vue-draggable-plus | 0.6.1 | Drag-and-drop cards between Phases in Kanban view | Vue 3 / Nuxt 3 compatible (existing frontend); wraps SortableJS; supports both component and directive APIs; use for the Pipe kanban column → column drag |
| brutils | 2.3.0 | Additional CPF/CNPJ utilities (format, generate, mask strip) | Use alongside validate-docbr when you need formatting helpers or test data generation; Python 3.10–3.14; Oct 2025 |
| py-moneyed | (transitive via django-money) | Money primitive with ISO 4217 currency support | Pulled in automatically by django-money; do NOT pin separately |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| django-fsm-log (jazzband) | Persist FSM transition history as audit records | Watch version — 3.1.0 is last release (inactive); evaluate carefully; Baserow already has audit_log infrastructure — may be better to hook into existing `Action` audit system via `post_transition` signal instead of adding this package |
| django-celery-beat | Already in stack (2.8.1) | SLA deadline Celery tasks scheduled via DB-backed beat — no new package needed |

---

## Installation

```bash
# Backend (add to pyproject.toml [project] dependencies)
django-fsm-2==4.1.0
holidays==0.91
validate-docbr==1.11.1
django-money==3.6.0

# Frontend (add to web-frontend/package.json dependencies)
npm install vue-draggable-plus@0.6.1
```

---

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| django-fsm-2 4.1.0 | viewflow.fsm (viewflow 2.x) | Only if you adopt the full Viewflow workflow framework — overkill given Baserow already has its own architecture patterns |
| django-fsm-2 4.1.0 | Hand-rolled state machine with TextChoices | Acceptable if Phase transitions are simple (< 5 states, no guards/conditions); but django-fsm-2 prevents illegal transitions at the model level which is critical for a workflow engine |
| holidays 0.91 | workalendar 17.0.0 | workalendar last released Jan 2023 (Python 3.11 max); choose it only if you need ANBIMA bank holiday calendar for financial SLAs (there is a community fork workalendar-brazil-anbima-calendar) |
| holidays 0.91 | python-networkdays | Missing timezone support; adequate only for simple day counts without time-of-day precision |
| validate-docbr 1.11.1 | pycpfcnpj | pycpfcnpj is less actively maintained; validate-docbr covers more document types in one dependency |
| validate-docbr 1.11.1 | brutils (standalone) | brutils 2.3.0 requires Python >=3.10 which matches the codebase; use brutils as supplement for utilities, validate-docbr for the primary validation logic |
| django-money 3.6.0 | DecimalField + CharField (DIY) | Acceptable if only one currency is ever used (e.g. BRL only); use DIY when adding django-money introduces unwanted migration complexity |
| vue-draggable-plus 0.6.1 | vuedraggable (SortableJS/Vue.Draggable) | Original vuedraggable is Vue 2 only (npm package); vue.draggable.next is unmaintained; vue-draggable-plus is the actively maintained Vue 3 successor |

---

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `django-fsm` (original, viewflow org) | Renamed to `viewflow.fsm` with breaking API in v3; original package archived | `django-fsm-2==4.1.0` (drop-in maintained fork at django-commons) |
| `django-fsm-log` as primary audit mechanism | Last released ~2023; minimal maintenance; Baserow already has a mature `Action`/`ActionType` audit log system | Hook into `post_transition` signal from django-fsm-2 and emit Baserow `Action` records via existing audit infrastructure |
| `vuedraggable` (npm package, Vue 2 version) | Vue 2 only — the actual frontend is Vue 3/Nuxt 3 | `vue-draggable-plus` |
| `businesstimedelta` | Last release Sep 2019; Python 3.4–3.7 only; incompatible with Python 3.14 | Use `holidays` library + custom business-hour arithmetic (see patterns below) |
| `workalendar` (alone for SLA) | Last released Jan 2023; max Python 3.11 tested; incompatible with Python 3.14 | `holidays` library (Python >=3.10, actively updated, Feb 2026) |
| `graphql-core` / Strawberry / Graphene | Project spec explicitly rules out GraphQL for v1.0 | Stay REST + DRF — consistent with entire Baserow codebase |
| Separate SLA microservice | Adds operational complexity; SLA is deadline arithmetic that fits naturally in Celery tasks | `django-celery-beat` (already in stack) + Celery periodic tasks |

---

## Stack Patterns by Variant

**If SLA requires only calendar-day business hours (no intraday time precision):**
- Use `holidays` + Python `datetime` arithmetic
- Store SLA deadline as `DateTimeField` on Phase; compute deadline on card entry
- Celery beat scans for overdue cards every 5–15 minutes

**If SLA requires intraday business-hour precision (e.g. "4 business hours from 9am–6pm"):**
- Use `holidays` to exclude public holidays
- Implement a `BusinessHoursCalculator` service class in `baserow_workflow.services.sla`
- Stores `sla_deadline_at` (UTC DateTimeField) computed at phase entry time
- Do NOT use businesstimedelta (Python 3.14 incompatible)

**If currency field needs multi-currency support:**
- Use `django-money` MoneyField: stores `amount` (Decimal) + `amount_currency` (CharField) as two DB columns
- Add `default_currency` configurable per-Pipe (default: BRL for Brazilian market)

**If currency field is BRL-only:**
- Use native `DecimalField(max_digits=14, decimal_places=2)` — zero new dependencies
- Simpler migration path, acceptable for v1.0

**For CPF field type:**
- Validate with `validate-docbr.CPF().validate(value)`
- Store as `CharField(max_length=14)` in formatted form `'000.000.000-00'`
- Strip formatting before DB write; reformat on read

**For CNPJ field type:**
- Validate with `validate-docbr.CNPJ().validate(value)`
- Store as `CharField(max_length=18)` in formatted form `'00.000.000/0001-00'`

**For Phase state machine (FSMField on Card model):**
- `phase` is a ForeignKey to `Phase`, not a FSMField — because phases are user-defined at runtime, not hardcoded enum values
- FSMField is used on Card for lifecycle status: `draft → active → completed → archived`
- Phase transitions (moving card from Phase A to Phase B) are guarded at the service layer using `@transition` on the lifecycle status plus custom phase-order validation

---

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| django-fsm-2==4.1.0 | Django 4.2, 5.0, 5.1, 5.2, 6.0 / Python 3.8–3.14 | Verified via PyPI classifier list |
| holidays==0.91 | Python >=3.10 | Python 3.14 compatible (Feb 2026 release) |
| validate-docbr==1.11.1 | Python 3 (py3 wheel) | Verified PyPI Jun 2025 |
| django-money==3.6.0 | Django 4.2, 5.0, 5.1, 5.2 / Python 3.10–3.13 | Verified PyPI Jan 2026; py-moneyed pulled transitively |
| vue-draggable-plus==0.6.1 | Vue 3 + Vue 2 | Wraps SortableJS; Vue 3.5.x compatible |
| brutils==2.3.0 | Python >=3.10, <4.0 | Python 3.14 compatible (Oct 2025) |

---

## Sources

- [django-fsm-2 PyPI](https://pypi.org/project/django-fsm-2/) — version 4.1.0, Django 5.2 support confirmed
- [django-commons/django-fsm-2 GitHub](https://github.com/django-commons/django-fsm-2) — maintained fork, drop-in replacement
- [django-money PyPI](https://pypi.org/project/django-money/) — version 3.6.0, Jan 2026
- [django-money docs](https://django-money.readthedocs.io/) — DRF serialization, locale formatting
- [holidays PyPI](https://pypi.org/project/holidays/) — version 0.91, Feb 2026, BR support
- [validate-docbr PyPI](https://pypi.org/project/validate-docbr/) — version 1.11.1, Jun 2025
- [brutils PyPI](https://pypi.org/project/brutils/) — version 2.3.0, Oct 2025
- [businesstimedelta PyPI](https://pypi.org/project/businesstimedelta/) — version 1.0.1, Sep 2019 (NOT recommended — Python 3.7 max)
- [workalendar PyPI](https://pypi.org/project/workalendar/) — version 17.0.0, Jan 2023 (NOT recommended — Python 3.11 max)
- [vue-draggable-plus GitHub](https://github.com/Alfred-Skyblue/vue-draggable-plus) — Vue 3 compatible, SortableJS-based
- [Baserow pyproject.toml](../../../backend/pyproject.toml) — actual Django 5.2.11, Python 3.14, Celery 5.6.2 confirmed
- [Baserow package.json](../../../web-frontend/package.json) — actual Nuxt 3.20.1, Vue 3.5.25 confirmed

---

*Stack research for: Baserow Workflow Engine (Pipes/Phases/Cards/SLAs)*
*Researched: 2026-02-25*
