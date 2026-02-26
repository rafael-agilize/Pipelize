"""
DST-safe business hours calculator for SLA governance.

All external inputs/outputs are UTC datetimes.
Internal arithmetic uses local time for day-boundary logic.

Constraints:
- NEVER use pytz — only zoneinfo.ZoneInfo
- Holiday set covers range(current_year, current_year + 3) to handle year boundaries
- UTC comparisons used for elapsed time to avoid DST wall-clock differences
"""
from datetime import date, datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo

import holidays


class BusinessHoursCalculator:
    """
    DST-safe business hours calculator.

    All external inputs/outputs are UTC datetimes.
    Internal arithmetic uses local time for day-boundary logic.
    """

    def __init__(self, work_calendar):
        self.tz = ZoneInfo(work_calendar.timezone)
        self.start_hour = work_calendar.work_start
        self.end_hour = work_calendar.work_end
        self.working_weekdays = set(work_calendar.working_days)
        self._build_holiday_set(work_calendar)

    def _build_holiday_set(self, cal):
        """Build the set of holiday dates covering current_year to current_year+2."""
        years = range(date.today().year, date.today().year + 3)
        self.holiday_dates = set(
            holidays.country_holidays(
                "BR",
                subdiv=cal.state_subdiv or None,
                years=years,
            ).keys()
        )
        for h in (cal.custom_holidays or []):
            self.holiday_dates.add(date.fromisoformat(h["date"]))

    def is_working_day(self, d: date) -> bool:
        """Return True if d is a configured working day and not a holiday."""
        return (
            d.weekday() in self.working_weekdays
            and d not in self.holiday_dates
        )

    def is_working_moment(self, dt_utc: datetime) -> bool:
        """Return True if dt_utc falls within working hours on a working day."""
        local_dt = dt_utc.astimezone(self.tz)
        if not self.is_working_day(local_dt.date()):
            return False
        return self.start_hour <= local_dt.time() < self.end_hour

    def _advance_to_working_time(self, local_dt: datetime) -> datetime:
        """Advance local_dt to the next valid working moment."""
        d = local_dt.date()
        t = local_dt.time()

        # If on a working day before work_start, snap to work_start
        if self.is_working_day(d) and t < self.start_hour:
            return local_dt.replace(
                hour=self.start_hour.hour,
                minute=self.start_hour.minute,
                second=0,
                microsecond=0,
            )

        # If within working hours on a working day, return as-is
        if self.is_working_day(d) and self.start_hour <= t < self.end_hour:
            return local_dt

        # Otherwise advance to next working day start
        return self._next_working_day_start(local_dt)

    def _next_working_day_start(self, local_dt: datetime) -> datetime:
        """Return a datetime at the start of the next working day after local_dt."""
        next_day = local_dt.date() + timedelta(days=1)
        while not self.is_working_day(next_day):
            next_day += timedelta(days=1)
        return datetime(
            next_day.year,
            next_day.month,
            next_day.day,
            self.start_hour.hour,
            self.start_hour.minute,
            tzinfo=self.tz,
        )

    def add_business_hours(self, start_utc: datetime, hours) -> datetime:
        """
        Add N business hours to start_utc, returning a UTC deadline.

        Uses UTC arithmetic for elapsed time to avoid DST wall-clock pitfalls.
        """
        if hours <= 0:
            return start_utc

        remaining_minutes = int(hours * 60)
        current = start_utc.astimezone(self.tz)
        current = self._advance_to_working_time(current)

        while remaining_minutes > 0:
            day_end = current.replace(
                hour=self.end_hour.hour,
                minute=self.end_hour.minute,
                second=0,
                microsecond=0,
            )
            # Compare in UTC to avoid DST wall-clock differences (Pitfall 1)
            _utc = ZoneInfo("UTC")
            minutes_today = int(
                (day_end.astimezone(_utc) - current.astimezone(_utc))
                .total_seconds()
                / 60
            )

            if remaining_minutes <= minutes_today:
                result = current.astimezone(_utc) + timedelta(
                    minutes=remaining_minutes
                )
                return result
            remaining_minutes -= minutes_today
            current = self._next_working_day_start(current)

        return current.astimezone(ZoneInfo("UTC"))

    def elapsed_business_hours(
        self, start_utc: datetime, end_utc: datetime
    ) -> float:
        """
        Calculate elapsed business hours between two UTC datetimes.

        Returns 0.0 if end_utc <= start_utc.
        Uses UTC arithmetic to avoid DST wall-clock pitfalls.
        """
        if end_utc <= start_utc:
            return 0.0

        _utc = ZoneInfo("UTC")
        total_minutes = 0
        current = start_utc.astimezone(self.tz)
        end_local = end_utc.astimezone(self.tz)

        current = self._advance_to_working_time(current)

        while current < end_local:
            day_end = current.replace(
                hour=self.end_hour.hour,
                minute=self.end_hour.minute,
                second=0,
                microsecond=0,
            )
            if end_local <= day_end:
                # End is within this working day — compute minutes in UTC
                minutes = int(
                    (end_utc - current.astimezone(_utc)).total_seconds() / 60
                )
                total_minutes += max(0, minutes)
                break
            else:
                minutes = int(
                    (day_end.astimezone(_utc) - current.astimezone(_utc))
                    .total_seconds()
                    / 60
                )
                total_minutes += minutes
                current = self._next_working_day_start(current)

        return total_minutes / 60.0
