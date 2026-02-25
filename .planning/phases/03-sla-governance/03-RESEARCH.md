# Phase 3: SLA Governance - Research

**Researched:** 2026-02-25
**Domain:** Business-hours SLA calculation with DST-safe timezone arithmetic, periodic Celery tasks, Django model design
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**SLA Configuration UX**
- Time limits expressed in **business hours** (e.g., 8h, 24h) — not business days
- SLA configuration lives in a **dedicated section inside pipe settings page** — not inline on the board
- Both per-phase limits and pipe-wide end-to-end limit are **optional** — admin can set either, both, or neither
- No visual preview of what the hours translate to in real time — just the input field

**Work Calendar Setup**
- Work Calendar is **per-pipe** — no shared calendars across pipes
- Brazilian public holidays **pre-loaded** using a holidays library; admin can add/remove custom holidays (e.g., municipal holidays)
- Business hours configured as **one start time and one end time** applied to all working days (e.g., 09:00–18:00)
- Working days are **configurable** via day-of-week checkboxes, defaulting to Mon–Fri

**Late/Expired Indicators**
- SLA status indicators appear in **card detail only** — board view stays clean
- Indicator shows a **colored badge + time remaining/overdue** text (e.g., "4h remaining" or "2h overdue")
- Three states only: **green** (on-time), **yellow** (late — phase limit exceeded), **red** (expired — pipe limit exceeded)
- No warning/approaching threshold state
- When a card is both late and expired, **expired (red) takes priority**

**Edge Case Behavior**
- When admin changes SLA limits, **recalculate all in-progress cards** retroactively — config always reflects reality
- When a card is moved backward to a previous phase, **reset the phase timer** — treat re-entry as a fresh start
- SLA tracking **stops when a card reaches the done/terminal phase** — final status is frozen
- If a phase has no time limit configured, **no phase-level SLA applies** but the pipe-wide timer keeps running — cards can't be "late" in that phase but can still become "expired" overall

### Claude's Discretion
- Exact layout and styling of the SLA section in pipe settings
- Badge component design and positioning within card detail
- Time formatting details (relative vs absolute time display)
- Error handling for invalid configurations
- Celery task scheduling internals and queue management

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| SLA-01 | Admin can set a time limit (lead time) per phase | SLAPolicy model with `phase_limit_hours` IntegerField nullable on Phase model |
| SLA-02 | Admin can set an end-to-end time limit per pipe | SLAPolicy model with `pipe_limit_hours` IntegerField nullable on Pipe model |
| SLA-03 | System marks cards as "late" when phase lead time is exceeded | Celery periodic task using `filter().update()` optimistic UPDATE pattern + sla_status field on Card |
| SLA-04 | System marks cards as "expired" when pipe-level time limit is exceeded | Same Celery task — also checks pipe deadline; expired takes priority per CONTEXT |
| SLA-05 | Admin can configure a Work Calendar (business hours, weekends, holidays) | WorkCalendar model on Pipe; holidays library 0.91 for BR public holidays; custom holidays stored as JSONField |
| SLA-06 | SLA calculations respect business hours only (exclude non-working time) | BusinessHoursCalculator service; iterates working intervals; DST-safe via zoneinfo + UTC storage |
| SLA-07 | Cards display visual SLA indicators (yellow for late, red for expired) | API serializer adds `sla_status` + `sla_time_remaining_seconds` fields consumed by Vue badge component |
| SLA-08 | SLA status is visible in both card detail and kanban board views | CONTEXT locks status to card detail only — REQUIREMENTS.md note contradicts CONTEXT; CONTEXT takes precedence (user decision) |
</phase_requirements>

---

## Summary

Phase 3 introduces SLA governance: per-phase and per-pipe time limits enforced using business-hours-only arithmetic with DST-safe timezone handling (America/Sao_Paulo). The system requires three distinct subsystems: a WorkCalendar model capturing business hours config, a BusinessHoursCalculator service computing deadlines and elapsed time, and a Celery periodic task that updates SLA status on cards in bulk.

The Python standard library's `zoneinfo` module (Python 3.14 on this project) is the correct tool for DST-safe datetime arithmetic — it handles fold/ambiguous times automatically when doing `timedelta` addition. The `holidays` library (v0.91, supports Python 3.10–3.14) provides Brazilian national and state-level public holidays out of the box, plus a dict-like `append()` API for custom holidays. The key constraint from STATE.md is explicit: use `zoneinfo` (not pytz), never use `businesstimedelta` or `workalendar` (Python 3.14 incompatible).

The Celery periodic task pattern is already established in this codebase: `@app.task(base=Singleton, raise_on_duplicate=False, queue="pipe_sla")` with `app.on_after_finalize.connect` for scheduling. The optimistic `filter().update()` bulk pattern avoids row-level locks for the SLA status sweep. All deadlines MUST be stored in UTC (Django `USE_TZ=True`, `TIME_ZONE="UTC"` already configured).

**Primary recommendation:** Store deadlines as UTC `DateTimeField`; compute business-hours intervals by iterating working days in local time via `ZoneInfo`; run a singleton Celery task on a 1-minute schedule updating SLA status with a bulk `filter().update()`.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `zoneinfo` | stdlib (Python 3.9+) | DST-aware timezone objects for datetime arithmetic | Built into Python 3.14, replaces pytz, handles fold/ambiguous correctly |
| `holidays` | 0.91 (Feb 2026) | Brazilian national + state public holidays as dict-like objects | Only mature BR-holidays library compatible with Python 3.14; workalendar is incompatible |
| `celery[redis]` | 5.6.2 (already installed) | Periodic SLA check task scheduling | Already in pyproject.toml; singleton pattern already in codebase |
| `celery-singleton` | 0.3.1 (already installed) | Prevent duplicate SLA check tasks | Already in pyproject.toml; pattern used in `usage/tasks.py` |
| `tzdata` | 2025.3 (already installed) | IANA timezone database for zoneinfo on systems without system tz | Already in pyproject.toml |
| Django ORM | (project version) | WorkCalendar + SLAPolicy models, bulk `.filter().update()` | Standard Baserow persistence layer |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `django-celery-beat` | 2.8.1 (already installed) | Persistent beat schedule storage | Already used; `app.on_after_finalize.connect` registers periodic tasks |
| `celery-redbeat` | 2.3.3 (already installed) | Redis-backed distributed beat scheduler | Already used; prevents duplicate beat instances in production |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `holidays` 0.91 | `workalendar` | workalendar is Python 3.14 incompatible — explicitly banned in STATE.md |
| `holidays` 0.91 | `businesstimedelta` | businesstimedelta is Python 3.14 incompatible — explicitly banned in STATE.md |
| `zoneinfo` | `pytz` | pytz uses deprecated `localize()` API; STATE.md explicitly bans pytz |
| Custom iteration loop | Pre-computed deadline table | Iteration is simpler, correct, and avoids cache invalidation; reasonable for ≤ 30 day SLAs |

**Installation:**
```bash
# holidays is NOT yet in pyproject.toml — must be added
# All other dependencies already present
pip install "holidays==0.91"
# Add to backend/pyproject.toml dependencies:
# "holidays==0.91",
```

---

## Architecture Patterns

### Recommended Project Structure

```
backend/src/baserow/contrib/pipe/
├── models.py                         # Add WorkCalendar + SLAPolicy models here
├── services/
│   └── business_hours.py             # BusinessHoursCalculator service
├── tasks.py                          # sla_check_task (Celery Singleton)
├── api/
│   ├── sla/
│   │   ├── serializers.py            # WorkCalendarSerializer, SLAPolicySerializer
│   │   ├── views.py                  # SLA settings CRUD endpoints
│   │   └── urls.py
│   └── urls.py                       # Register sla/ routes

backend/tests/baserow/contrib/pipe/
├── test_business_hours_calculator.py # Full DST edge case unit tests
├── test_sla_models.py                # WorkCalendar + SLAPolicy model tests
└── test_sla_check_task.py            # Celery task behaviour tests
```

### Pattern 1: Celery Singleton Periodic Task (Established Codebase Pattern)

**What:** A periodic task that cannot run twice simultaneously; drops duplicate invocations silently.
**When to use:** Any background sweep job (SLA check, storage calculation, cleanup).
**Example (from `baserow/core/usage/tasks.py`):**

```python
# Source: backend/src/baserow/core/usage/tasks.py (verified in codebase)
from celery_singleton import Singleton
from baserow.config.celery import app

SLA_CHECK_MINUTES = 1
SLA_CHECK_TIME_LIMIT = 60 * SLA_CHECK_MINUTES

@app.task(
    base=Singleton,
    queue="pipe_sla",            # dedicated queue
    raise_on_duplicate=False,    # silently skip; do not raise
    soft_time_limit=SLA_CHECK_TIME_LIMIT,
    time_limit=SLA_CHECK_TIME_LIMIT,
    lock_expiry=SLA_CHECK_TIME_LIMIT,
)
def sla_check_task():
    from baserow.contrib.pipe.services.sla import SLAHandler
    SLAHandler.run_sla_sweep()

@app.on_after_finalize.connect
def setup_periodic_tasks(sender, **kwargs):
    from datetime import timedelta
    sender.add_periodic_task(
        timedelta(minutes=SLA_CHECK_MINUTES),
        sla_check_task.s(),
    )
```

Add to `CELERY_TASK_ROUTES` in `base.py`:
```python
"baserow.contrib.pipe.tasks.sla_check_task": {"queue": "pipe_sla"},
```

### Pattern 2: Optimistic Bulk UPDATE for Status Sweep

**What:** Update SLA status on many cards atomically without row-level locks.
**When to use:** Periodic sweeps where you check a condition and set a field on matching rows.

```python
# Source: Django ORM queryset API (verified pattern)
from django.utils import timezone
from django.db.models import Q

now_utc = timezone.now()

# Mark expired (pipe deadline passed)
Card.objects.filter(
    pipe__sla_policy__isnull=False,
    sla_pipe_deadline__lt=now_utc,
    sla_status__in=["on_time", "late"],
    phase__is_terminal=False,
).update(sla_status="expired")

# Mark late (phase deadline passed, not already expired)
Card.objects.filter(
    sla_phase_deadline__lt=now_utc,
    sla_status="on_time",
    phase__is_terminal=False,
).update(sla_status="late")
```

### Pattern 3: DST-Safe Business Hours Deadline Calculation

**What:** Compute UTC deadline from a start time + N business hours, respecting working hours, non-working days, and DST transitions.
**When to use:** `SLAHandler.initialize_deadlines()` (on card creation) and `SLAHandler.reset_phase_deadline()` (on phase transition).

```python
# Source: Python docs zoneinfo (HIGH confidence), business logic custom
from zoneinfo import ZoneInfo
from datetime import datetime, timedelta, date, time as dtime
import holidays

class BusinessHoursCalculator:
    """
    DST-safe business hours calculator.
    Always receives/returns UTC datetimes externally.
    Converts to local time for day-boundary arithmetic only.
    """

    def __init__(self, work_calendar):
        self.tz = ZoneInfo(work_calendar.timezone)  # e.g. "America/Sao_Paulo"
        self.start_hour = work_calendar.work_start  # datetime.time
        self.end_hour = work_calendar.work_end      # datetime.time
        self.working_weekdays = set(work_calendar.working_days)  # {0..6}, Mon=0
        self._build_holiday_set(work_calendar)

    def _build_holiday_set(self, cal):
        """Build merged holiday set: BR national + custom per-pipe holidays."""
        years = range(date.today().year, date.today().year + 3)
        self.holiday_dates = set(
            holidays.country_holidays("BR", subdiv=cal.state_subdiv or None, years=years).keys()
        )
        # Merge custom holidays stored as JSONField: [{"date": "2026-06-19", "name": "..."}]
        for h in (cal.custom_holidays or []):
            self.holiday_dates.add(date.fromisoformat(h["date"]))

    def is_working_moment(self, dt_utc: datetime) -> bool:
        """True if dt_utc falls within a working moment in local time."""
        local_dt = dt_utc.astimezone(self.tz)
        if local_dt.weekday() not in self.working_weekdays:
            return False
        if local_dt.date() in self.holiday_dates:
            return False
        return self.start_hour <= local_dt.time() < self.end_hour

    def add_business_hours(self, start_utc: datetime, hours: int) -> datetime:
        """
        Add `hours` business hours to start_utc, returning UTC deadline.
        DST-safe: arithmetic is done in local time, then converted back to UTC.
        """
        remaining = hours * 60  # work in minutes for precision
        current = start_utc.astimezone(self.tz)

        # Advance to first working moment if not already in one
        current = self._advance_to_working_time(current)

        while remaining > 0:
            # Minutes until end of this working day
            day_end = current.replace(
                hour=self.end_hour.hour,
                minute=self.end_hour.minute,
                second=0, microsecond=0
            )
            minutes_today = int((day_end - current).total_seconds() / 60)

            if remaining <= minutes_today:
                result_local = current + timedelta(minutes=remaining)
                return result_local.astimezone(ZoneInfo("UTC"))

            remaining -= minutes_today
            # Move to start of next working day
            current = self._next_working_day_start(current)

        return current.astimezone(ZoneInfo("UTC"))

    def _advance_to_working_time(self, local_dt: datetime) -> datetime:
        """Skip non-working time and land on the next working moment."""
        # ... (check weekday, holiday, time bounds; advance day if needed)

    def _next_working_day_start(self, local_dt: datetime) -> datetime:
        """Return datetime at work_start of the next valid working day."""
        next_day = local_dt.date() + timedelta(days=1)
        while True:
            if next_day.weekday() in self.working_weekdays and next_day not in self.holiday_dates:
                return datetime(
                    next_day.year, next_day.month, next_day.day,
                    self.start_hour.hour, self.start_hour.minute,
                    tzinfo=self.tz
                )
            next_day += timedelta(days=1)
```

### Pattern 4: holidays Library — BR + Custom Holidays

```python
# Source: PyPI holidays 0.91 docs (HIGH confidence)
import holidays

# National BR holidays (all states share these)
br = holidays.country_holidays("BR", years=2026)

# State-level (e.g., São Paulo adds Revolução Constitucionalista July 9)
br_sp = holidays.country_holidays("BR", subdiv="SP", years=2026)

# Check if date is holiday
from datetime import date
print(date(2026, 1, 1) in br_sp)  # True — New Year

# Add custom (municipal) holidays via append()
br_sp.append({date(2026, 11, 20): "Consciência Negra municipal"})
```

**Note:** `holidays` is NOT currently installed in the project venv. It must be added to `backend/pyproject.toml`.

### Anti-Patterns to Avoid

- **Using pytz `localize()`:** Banned in STATE.md. Use `ZoneInfo` constructor directly.
- **Storing deadlines in local time:** All `DateTimeField` values must be UTC (Django enforces with `USE_TZ=True`).
- **Subtracting two aware datetimes in the same timezone:** Returns wall-clock difference ignoring DST. Always compare UTC directly: `deadline_utc < now_utc`.
- **Using `businesstimedelta` or `workalendar`:** Both Python 3.14 incompatible — explicitly banned in STATE.md.
- **Row-level lock in SLA sweep:** Using `select_for_update()` in the periodic task would serialize writes per-row. Use bulk `filter().update()` instead.
- **Caching holiday sets indefinitely:** Holiday sets should be rebuilt per-year or at WorkCalendar config change. Cache by `(calendar_id, year)` with appropriate invalidation.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Brazilian public holidays | Custom hardcoded date list | `holidays.country_holidays("BR", subdiv="SP")` | Maintained annually; handles movable feasts (Carnival, Corpus Christi) algorithmically |
| DST timezone objects | Manual UTC offset tables | `ZoneInfo("America/Sao_Paulo")` from stdlib | Handles historical offset changes, DST transitions, fold correctly |
| Singleton task deduplication | Redis lock in task body | `celery-singleton` (already installed) | Proven pattern already used in `usage/tasks.py` and `core/tasks.py` |
| Periodic beat scheduling | Manual cron | `app.on_after_finalize.connect` + `add_periodic_task` | Already the Baserow pattern (snapshots, usage, import_export tasks) |

**Key insight:** Business hours arithmetic is deceptively complex. The holiday library handles movable feasts (Carnival is 47 days before Easter, Corpus Christi is 60 days after Easter) which cannot be hardcoded. Do not hand-roll holiday logic.

---

## Common Pitfalls

### Pitfall 1: DST Transition — "Fall Back" Creates a 25-hour Day

**What goes wrong:** In America/Sao_Paulo, when clocks fall back, a calendar day has 25 wall-clock hours. If business hours are 09:00–18:00 and you compute "hours until end of day" as `(end_time - current_time).total_seconds()`, you can get an incorrect result near the transition.
**Why it happens:** Subtracting aware datetimes in the same timezone returns civil time difference, not physical elapsed time.
**How to avoid:** Always convert both endpoints to UTC before subtracting: `(day_end_utc - current_utc).total_seconds()`.
**Warning signs:** Tests at DST boundary dates give off-by-one results on business hour count.

### Pitfall 2: Brazil DST Status (2025–2026)

**What goes wrong:** Brazil suspended DST nationally in 2019. However, some Brazilian states (e.g., Mato Grosso do Sul) had state-level changes. Code that hard-codes "Brazil always observes DST" or "never observes DST" will break.
**Why it happens:** Stale assumptions about DST in South America.
**How to avoid:** Rely exclusively on `ZoneInfo("America/Sao_Paulo")` from the `tzdata` package (already installed at 2025.3) — it tracks current IANA rules. Never hardcode offsets.
**Warning signs:** `datetime.now(ZoneInfo("America/Sao_Paulo")).utcoffset()` returning unexpected values.

### Pitfall 3: holidays Library — Year Boundary

**What goes wrong:** `holidays.country_holidays("BR", years=2026)` only knows 2026 holidays. A deadline computed in November 2026 may extend past January 1, 2027 — and `date(2027, 1, 1) in br` returns `False` (New Year not found in the 2026-only set).
**Why it happens:** The holidays object is keyed per year at construction time.
**How to avoid:** Always construct the holiday set for `range(current_year, current_year + 3)` to cover deadlines up to 3 years out.
**Warning signs:** Business day calculations crossing year boundaries skip New Year's Day.

### Pitfall 4: SLA Status Retroactive Recalculation on Config Change

**What goes wrong:** Admin changes `phase_limit_hours` from 24h to 8h. Cards that were "on_time" under the old config may need to become "late" immediately.
**Why it happens:** CONTEXT.md requires: "recalculate all in-progress cards retroactively."
**How to avoid:** In the pipe settings serializer `save()` method (or a post-save signal), trigger a `sla_check_task.delay()` to force an immediate sweep after config change. Do NOT wait for the next periodic run.
**Warning signs:** After admin lowers SLA limit, cards don't turn yellow for several minutes.

### Pitfall 5: SLA Status Freeze at Terminal Phase

**What goes wrong:** A card enters the "Done" phase. The SLA sweep continues marking it late/expired.
**Why it happens:** No terminal phase filter in the bulk update query.
**How to avoid:** All bulk update queries must include `phase__is_terminal=False` (or equivalent flag). SLA tracking must also be frozen at the moment of phase transition — `sla_phase_deadline` should be set to NULL when card enters terminal phase.
**Warning signs:** "Done" cards showing yellow/red badges in card detail.

### Pitfall 6: holidays `append()` vs `update()` Confusion

**What goes wrong:** Calling `h.update(years=[2027])` adds new years of holidays to the object (correct). But `h.update({date(2026,6,1): "Custom"})` also works as dict-style update. These two signatures are overloaded.
**How to avoid:** Use `h.append({date: name})` for custom dates. Use `h.update(years=[year])` for adding holiday years.

---

## Code Examples

Verified patterns from codebase and official sources:

### WorkCalendar Model Design

```python
# Source: django.db.models (standard), holidays 0.91 API design
# File: backend/src/baserow/contrib/pipe/models.py

class WorkCalendar(models.Model):
    """Per-pipe work calendar configuration."""

    pipe = models.OneToOneField(
        "pipe.Pipe",
        on_delete=models.CASCADE,
        related_name="work_calendar",
    )
    timezone = models.CharField(
        max_length=64,
        default="America/Sao_Paulo",
        help_text="IANA timezone name (e.g. 'America/Sao_Paulo')",
    )
    work_start = models.TimeField(default=dtime(9, 0))
    work_end = models.TimeField(default=dtime(18, 0))
    # Bitmask or JSONField of weekdays. Store as list [0,1,2,3,4] = Mon-Fri
    working_days = models.JSONField(
        default=list,
        help_text="List of ISO weekday ints (0=Mon ... 6=Sun)",
    )
    state_subdiv = models.CharField(
        max_length=2,
        blank=True,
        default="SP",
        help_text="BR state code for state-level public holidays (e.g. 'SP')",
    )
    # Custom holidays: [{"date": "YYYY-MM-DD", "name": "Holiday Name"}, ...]
    custom_holidays = models.JSONField(
        default=list,
        blank=True,
    )

    class Meta:
        app_label = "pipe"
```

### SLAPolicy Model Design

```python
# File: backend/src/baserow/contrib/pipe/models.py

class SLAPolicy(models.Model):
    """SLA time limits for a pipe. Both limits are optional."""

    pipe = models.OneToOneField(
        "pipe.Pipe",
        on_delete=models.CASCADE,
        related_name="sla_policy",
    )
    # Per-phase limit in business hours; 0 or NULL = no phase limit
    phase_limit_hours = models.PositiveIntegerField(null=True, blank=True)
    # End-to-end pipe limit in business hours; 0 or NULL = no pipe limit
    pipe_limit_hours = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        app_label = "pipe"
```

### Card SLA Fields (to add on Card model in Phase 2)

```python
# To be added on the Card model (Phase 2 defines Card, Phase 3 extends it)

SLA_STATUS_CHOICES = [
    ("on_time", "On Time"),
    ("late", "Late"),
    ("expired", "Expired"),
]

# Fields to add to Card model:
sla_status = models.CharField(
    max_length=10,
    choices=SLA_STATUS_CHOICES,
    default="on_time",
    db_index=True,
)
sla_phase_deadline = models.DateTimeField(
    null=True, blank=True,
    help_text="UTC deadline for current phase SLA; NULL if no phase limit or terminal phase",
)
sla_pipe_deadline = models.DateTimeField(
    null=True, blank=True,
    help_text="UTC deadline for end-to-end pipe SLA; NULL if no pipe limit or terminal phase",
)
sla_phase_entered_at = models.DateTimeField(
    null=True, blank=True,
    help_text="UTC timestamp when card entered current phase (for phase timer reset on backward move)",
)
```

### Celery Singleton Task (Established Pattern from codebase)

```python
# Source: baserow/core/usage/tasks.py pattern (verified in codebase)
# File: backend/src/baserow/contrib/pipe/tasks.py

from datetime import timedelta
from celery_singleton import Singleton
from baserow.config.celery import app

SLA_CHECK_MINUTES = 1
SLA_CHECK_TIME_LIMIT = 60 * SLA_CHECK_MINUTES

@app.task(
    base=Singleton,
    queue="pipe_sla",
    raise_on_duplicate=False,
    soft_time_limit=SLA_CHECK_TIME_LIMIT,
    time_limit=SLA_CHECK_TIME_LIMIT,
    lock_expiry=SLA_CHECK_TIME_LIMIT,
)
def sla_check_task():
    from baserow.contrib.pipe.services.sla import SLAHandler
    SLAHandler.run_sla_sweep()

@app.on_after_finalize.connect
def setup_periodic_tasks(sender, **kwargs):
    sender.add_periodic_task(
        timedelta(minutes=SLA_CHECK_MINUTES),
        sla_check_task.s(),
    )
```

Register queue in settings:
```python
# backend/src/baserow/config/settings/base.py — add to CELERY_TASK_ROUTES:
"baserow.contrib.pipe.tasks.sla_check_task": {"queue": "pipe_sla"},
```

### Bulk SLA Status Update (Optimistic UPDATE WHERE Pattern)

```python
# Source: Django ORM (verified), pattern from database rows handler (select_for_update of=("self",))
from django.utils import timezone

def run_sla_sweep():
    now = timezone.now()  # UTC

    # Highest priority first: mark expired (pipe limit breached)
    Card.objects.filter(
        sla_pipe_deadline__lt=now,
        sla_pipe_deadline__isnull=False,
        sla_status__in=["on_time", "late"],
        phase__is_terminal=False,
    ).update(sla_status="expired")

    # Mark late (phase limit breached, not already expired)
    Card.objects.filter(
        sla_phase_deadline__lt=now,
        sla_phase_deadline__isnull=False,
        sla_status="on_time",
        phase__is_terminal=False,
    ).update(sla_status="late")
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `pytz` + `localize()` | `zoneinfo.ZoneInfo` (stdlib) | Python 3.9 (2020), PEP 615 | pytz officially deprecated; zoneinfo is the stdlib standard |
| `workalendar` for BR holidays | `holidays` library | 2021–2022 | workalendar unmaintained for Python 3.12+, Python 3.14 incompatible |
| Celery `CELERYBEAT_SCHEDULE` in settings | `app.on_after_finalize.connect` + `add_periodic_task` | Celery 4+ | Dynamic registration; no restart needed; matches Baserow pattern |
| Brazil observes DST (UTC-2/UTC-3) | Brazil suspended DST in 2019 (UTC-3 year-round for São Paulo) | 2019 | `tzdata` 2025.3 reflects this; safe to rely on IANA data |

**Deprecated/outdated:**
- `pytz`: Use `zoneinfo` — pytz still works but STATE.md explicitly bans it
- `workalendar`: Python 3.14 incompatible — STATE.md explicitly bans it
- `businesstimedelta`: Python 3.14 incompatible — STATE.md explicitly bans it

---

## Open Questions

1. **Phase 2 Card Model Coupling**
   - What we know: Phase 3 requires `sla_status`, `sla_phase_deadline`, `sla_pipe_deadline`, `sla_phase_entered_at` on the Card model. Phase 2 defines the Card model.
   - What's unclear: Phase 2 is not yet implemented. Phase 3 either needs to add a migration that extends the Phase 2 Card model, or Phase 2 must include these fields as NULLable stubs.
   - Recommendation: Plan 03-02 should add a migration extending the Card model. Keep fields nullable with NULL = "not yet tracked" semantics.

2. **Phase Terminal Flag**
   - What we know: SLA tracking stops at terminal phase. The SLA sweep filters by `phase__is_terminal=False`.
   - What's unclear: Phase 2 may or may not add an `is_terminal` flag on the Phase model.
   - Recommendation: Phase 3 plan must include adding `is_terminal` to Phase model if Phase 2 doesn't define it.

3. **holidays Library Not Yet in pyproject.toml**
   - What we know: `holidays` 0.91 is not installed in the project venv. `tzdata` IS already installed (2025.3).
   - What's unclear: Whether any compatibility issues exist with Python 3.14 (requires `>=3.10`; should be fine).
   - Recommendation: Plan 03-01 must add `"holidays==0.91"` to `backend/pyproject.toml` as its first action.

4. **SLA-08 vs CONTEXT Conflict**
   - What we know: REQUIREMENTS.md SLA-08 says "visible in both card detail and kanban board views." CONTEXT.md (user decision) says "card detail only — board view stays clean."
   - What's unclear: Nothing — CONTEXT.md represents a later, binding user decision that overrides the requirement.
   - Recommendation: Implement card detail only. If VIEW-03 (Phase 7) re-enables kanban indicators, it will do so from the same API fields.

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest + pytest-django |
| Config file | `backend/pytest.ini` |
| Quick run command | `cd backend && python -m pytest tests/baserow/contrib/pipe/ -x --no-header -q` |
| Full suite command | `cd backend && python -m pytest tests/baserow/contrib/pipe/ --no-header -q` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SLA-01 | Admin sets phase time limit; SLAPolicy model persists it | unit | `pytest tests/baserow/contrib/pipe/test_sla_models.py::test_sla_policy_phase_limit -x` | ❌ Wave 0 |
| SLA-02 | Admin sets pipe-level time limit; SLAPolicy model persists it | unit | `pytest tests/baserow/contrib/pipe/test_sla_models.py::test_sla_policy_pipe_limit -x` | ❌ Wave 0 |
| SLA-03 | Card becomes "late" after phase deadline passes | unit | `pytest tests/baserow/contrib/pipe/test_sla_check_task.py::test_card_becomes_late -x` | ❌ Wave 0 |
| SLA-04 | Card becomes "expired" after pipe deadline passes | unit | `pytest tests/baserow/contrib/pipe/test_sla_check_task.py::test_card_becomes_expired -x` | ❌ Wave 0 |
| SLA-05 | WorkCalendar model stores hours/days/holidays; BR holidays pre-loaded | unit | `pytest tests/baserow/contrib/pipe/test_work_calendar.py -x` | ❌ Wave 0 |
| SLA-06 | Business hours calculator excludes weekends, holidays, off-hours | unit (DST edge cases) | `pytest tests/baserow/contrib/pipe/test_business_hours_calculator.py -x` | ❌ Wave 0 |
| SLA-07 | Card detail API returns sla_status + sla_time_remaining_seconds | unit | `pytest tests/baserow/contrib/pipe/test_sla_api.py::test_card_detail_sla_fields -x` | ❌ Wave 0 |
| SLA-08 | (Card detail only per CONTEXT; board view deferred to Phase 7) | unit | `pytest tests/baserow/contrib/pipe/test_sla_api.py::test_sla_status_card_detail_only -x` | ❌ Wave 0 |

### DST Edge Cases Required in test_business_hours_calculator.py

These specific test cases MUST exist per the phase plan description "full unit test suite with DST edge cases":

1. **Normal business hours addition** — 8h starting 09:00 Mon → lands 18:00 Mon (same day)
2. **Cross-day** — 8h starting 14:00 Mon → crosses to next day
3. **Weekend skip** — 8h starting 16:00 Fri → skips to Mon morning
4. **Holiday skip** — 8h starting day before BR holiday → skips holiday
5. **DST boundary (America/Sao_Paulo fall-back)** — deadline computed across DST transition is correct to the minute
6. **Year boundary** — deadline spans Dec 31 / Jan 1 (holiday set covers New Year)
7. **Custom holiday** — custom appended date is respected as non-working
8. **Terminal phase** — SLA sweep ignores cards in terminal phase

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/baserow/contrib/pipe/ -x --no-header -q`
- **Per wave merge:** `cd backend && python -m pytest tests/baserow/contrib/pipe/ --no-header -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/baserow/contrib/pipe/test_business_hours_calculator.py` — covers SLA-06, DST edge cases (Plan 03-01)
- [ ] `tests/baserow/contrib/pipe/test_work_calendar.py` — covers SLA-05 (Plan 03-01)
- [ ] `tests/baserow/contrib/pipe/test_sla_models.py` — covers SLA-01, SLA-02 (Plan 03-02)
- [ ] `tests/baserow/contrib/pipe/test_sla_check_task.py` — covers SLA-03, SLA-04 (Plan 03-03)
- [ ] `tests/baserow/contrib/pipe/test_sla_api.py` — covers SLA-07, SLA-08 (Plan 03-03)

---

## Sources

### Primary (HIGH confidence)
- Python stdlib `zoneinfo` docs — DST arithmetic, `fold` attribute, `ZoneInfo` constructor
- `backend/src/baserow/core/usage/tasks.py` — verified Celery Singleton pattern with `raise_on_duplicate=False`, `lock_expiry`, `queue` parameters
- `backend/src/baserow/celery_singleton_backend.py` — verified `RedisBackendForSingleton` custom backend
- `backend/src/baserow/config/settings/base.py` — verified `CELERY_TASK_ROUTES`, `USE_TZ=True`, `TIME_ZONE="UTC"`, `celery-singleton==0.3.1`, `celery-redbeat==2.3.3`, `tzdata==2025.3`
- `backend/pyproject.toml` — verified `requires-python = "==3.14.*"`; `holidays` NOT present
- PyPI `holidays` 0.91 (released Feb 16, 2026) — verified Python 3.10–3.14 support, BR state-level holidays, `append()` API

### Secondary (MEDIUM confidence)
- PyPI holidays 0.91 page + readthedocs examples — `holidays.country_holidays("BR", subdiv="SP")`, `append()` for custom dates, `HolidayBase` for custom classes
- WebSearch results on celery-singleton `raise_on_duplicate=False`, `lock_expiry` semantics — confirmed by codebase usage

### Tertiary (LOW confidence)
- WebSearch on DST handling in business hours calculations — general principles confirmed by Python stdlib docs; specific BR DST 2019 suspension confirmed via `tzdata` implicit evidence

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all core libraries verified in pyproject.toml or pypi.org; `holidays` version confirmed on PyPI Feb 2026
- Architecture: HIGH — Celery patterns verified directly from codebase files; Django ORM patterns verified
- Pitfalls: HIGH for library exclusions (STATE.md locked); MEDIUM for DST edge cases (zoneinfo behavior verified via stdlib docs, specific Brazil 2019 DST suspension verified via tzdata)

**Research date:** 2026-02-25
**Valid until:** 2026-05-25 (90 days — stdlib and locked decisions stable; `holidays` version pin ensures reproducibility)
