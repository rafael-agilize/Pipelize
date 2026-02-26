"""
Tests for BusinessHoursCalculator.

RED phase: all tests fail until BusinessHoursCalculator is implemented.

Tests cover:
- Same-day business hours calculation
- Cross-day business hours (spilling to next day)
- Weekend skip
- Brazilian public holiday skip
- DST boundary validation for America/Sao_Paulo (no DST since 2019)
- Year boundary (New Year's Day holiday skip, holiday set covers current_year+2)
- Custom holiday respected
- Edge case: 0h added returns same time
- Start outside working hours advances to work_start
- Start on weekend advances to Monday
- is_working_moment inside/outside/weekend/holiday
- elapsed_business_hours: same day and across weekend
"""
import pytest
from datetime import datetime, date, time as dtime
from zoneinfo import ZoneInfo
from unittest.mock import Mock


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

SAO_PAULO = ZoneInfo("America/Sao_Paulo")
UTC = ZoneInfo("UTC")


def _make_calendar(
    tz="America/Sao_Paulo",
    start=dtime(9, 0),
    end=dtime(18, 0),
    days=None,
    subdiv="SP",
    custom=None,
):
    """Create a mock WorkCalendar with the given config."""
    cal = Mock()
    cal.timezone = tz
    cal.work_start = start
    cal.work_end = end
    cal.working_days = days if days is not None else [0, 1, 2, 3, 4]
    cal.state_subdiv = subdiv
    cal.custom_holidays = custom or []
    return cal


def _local_to_utc(year, month, day, hour, minute=0, tz=SAO_PAULO):
    """Helper: create a local datetime and return it as UTC."""
    local = datetime(year, month, day, hour, minute, tzinfo=tz)
    return local.astimezone(UTC)


# ---------------------------------------------------------------------------
# add_business_hours tests
# ---------------------------------------------------------------------------


def test_same_day_business_hours():
    """
    Start: Mon 2026-01-05 09:00 local (12:00 UTC, America/Sao_Paulo is UTC-3).
    Work window is 09:00-18:00 (9 hours). Add 9h (full working day)
    -> deadline 18:00 local (21:00 UTC) same day.
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    # 2026-01-05 is a Monday
    start_utc = _local_to_utc(2026, 1, 5, 9, 0)
    result = calc.add_business_hours(start_utc, 9)

    expected_local = datetime(2026, 1, 5, 18, 0, tzinfo=SAO_PAULO)
    assert result.astimezone(SAO_PAULO) == expected_local


def test_cross_day_business_hours():
    """
    Start: Mon 2026-01-05 14:00 local. Add 8h.
    4h left today (14:00-18:00), 4h next day (09:00-13:00 Tue).
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    start_utc = _local_to_utc(2026, 1, 5, 14, 0)
    result = calc.add_business_hours(start_utc, 8)

    expected_local = datetime(2026, 1, 6, 13, 0, tzinfo=SAO_PAULO)
    assert result.astimezone(SAO_PAULO) == expected_local


def test_weekend_skip():
    """
    Start: Fri 2026-01-09 16:00 local. Add 8h.
    2h left Fri (16:00-18:00), skip Sat+Sun, 6h Mon (09:00-15:00 Mon 2026-01-12).
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    start_utc = _local_to_utc(2026, 1, 9, 16, 0)
    result = calc.add_business_hours(start_utc, 8)

    expected_local = datetime(2026, 1, 12, 15, 0, tzinfo=SAO_PAULO)
    assert result.astimezone(SAO_PAULO) == expected_local


def test_holiday_skip():
    """
    Start: 2025-12-31 Wed 16:00 local. Add 8h.
    2h left Dec 31 (16:00-18:00), skip Jan 1 2026 (New Year holiday),
    6h Jan 2 Fri (09:00-15:00).
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    start_utc = _local_to_utc(2025, 12, 31, 16, 0)
    result = calc.add_business_hours(start_utc, 8)

    expected_local = datetime(2026, 1, 2, 15, 0, tzinfo=SAO_PAULO)
    assert result.astimezone(SAO_PAULO) == expected_local


def test_dst_boundary_sao_paulo():
    """
    Brazil suspended DST in 2019. Verify that America/Sao_Paulo stays at
    UTC-3 across the historical DST transition month (November).
    A deadline computed in November 2026 should not have off-by-one-hour errors,
    because the UTC offset is always -03:00 (no DST).

    Nov 2 (Finados) and Nov 15 (Proclamação da República) are holidays.
    Use Nov 9 2026 (Mon, no holiday) as the start date.
    Work window: 09:00-18:00 (9h). Add 9h -> deadline 18:00 same day.
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    # Nov 9 2026 is a Monday with no holiday
    start_utc = _local_to_utc(2026, 11, 9, 9, 0)
    result = calc.add_business_hours(start_utc, 9)

    # Should be Mon 18:00 local (same day, full 9h work day)
    result_local = result.astimezone(SAO_PAULO)
    assert result_local.year == 2026
    assert result_local.month == 11
    assert result_local.day == 9
    assert result_local.hour == 18
    assert result_local.minute == 0

    # Verify UTC offset is -3 (no DST)
    utc_offset = result_local.utcoffset()
    assert utc_offset.total_seconds() == -3 * 3600


def test_year_boundary():
    """
    Start: 2026-12-30 Wed 16:00 local. Add 16h.
    Work window: 09:00-18:00 (9h/day).

    Dec 30 Wed: 2h left (16:00-18:00). Remaining: 14h.
    Dec 31 Thu: full 9h day. Remaining: 5h.
    Jan 1 2027: New Year holiday, skip.
    Jan 2 2027: Saturday, skip.
    Jan 3 2027: Sunday, skip.
    Jan 4 2027 Mon: 09:00 + 5h = 14:00.

    Total: 2 + 9 + 5 = 16h.
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    start_utc = _local_to_utc(2026, 12, 30, 16, 0)
    result = calc.add_business_hours(start_utc, 16)

    expected_local = datetime(2027, 1, 4, 14, 0, tzinfo=SAO_PAULO)
    assert result.astimezone(SAO_PAULO) == expected_local


def test_custom_holiday_respected():
    """
    Custom holiday on 2026-06-19 (Fri, Corpus Christi adjacent municipal).
    Start: 2026-06-18 Thu 16:00, add 8h.
    2h left Thu (16:00-18:00), skip Jun 19 (custom holiday, Fri),
    skip Jun 20 (Sat), skip Jun 21 (Sun),
    6h Mon Jun 22 (09:00-15:00).
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    custom = [{"date": "2026-06-19", "name": "Municipal holiday"}]
    cal = _make_calendar(custom=custom)
    calc = BusinessHoursCalculator(cal)

    start_utc = _local_to_utc(2026, 6, 18, 16, 0)
    result = calc.add_business_hours(start_utc, 8)

    expected_local = datetime(2026, 6, 22, 15, 0, tzinfo=SAO_PAULO)
    assert result.astimezone(SAO_PAULO) == expected_local


def test_terminal_already_in_working_hours():
    """
    Start exactly at 09:00, add 0h -> returns same time (edge case).
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    start_utc = _local_to_utc(2026, 1, 5, 9, 0)
    result = calc.add_business_hours(start_utc, 0)

    assert result == start_utc


def test_start_outside_working_hours_advances():
    """
    Start: Mon 2026-01-05 07:00 local, add 1h.
    Advances to 09:00 start, adds 1h -> 10:00.
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    start_utc = _local_to_utc(2026, 1, 5, 7, 0)
    result = calc.add_business_hours(start_utc, 1)

    expected_local = datetime(2026, 1, 5, 10, 0, tzinfo=SAO_PAULO)
    assert result.astimezone(SAO_PAULO) == expected_local


def test_start_on_weekend_advances_to_monday():
    """
    Start: Sat 2026-01-10 12:00 local, add 1h.
    Advances to Mon 2026-01-12 09:00 + 1h = 10:00.
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    start_utc = _local_to_utc(2026, 1, 10, 12, 0)
    result = calc.add_business_hours(start_utc, 1)

    expected_local = datetime(2026, 1, 12, 10, 0, tzinfo=SAO_PAULO)
    assert result.astimezone(SAO_PAULO) == expected_local


# ---------------------------------------------------------------------------
# is_working_moment tests
# ---------------------------------------------------------------------------


def test_is_working_moment_inside():
    """Mon 2026-01-05 12:00 local -> True."""
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    dt_utc = _local_to_utc(2026, 1, 5, 12, 0)
    assert calc.is_working_moment(dt_utc) is True


def test_is_working_moment_outside_hours():
    """Mon 2026-01-05 20:00 local -> False."""
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    dt_utc = _local_to_utc(2026, 1, 5, 20, 0)
    assert calc.is_working_moment(dt_utc) is False


def test_is_working_moment_weekend():
    """Sat 2026-01-10 12:00 local -> False."""
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    dt_utc = _local_to_utc(2026, 1, 10, 12, 0)
    assert calc.is_working_moment(dt_utc) is False


def test_is_working_moment_holiday():
    """Jan 1 2026 12:00 local (New Year) -> False."""
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    dt_utc = _local_to_utc(2026, 1, 1, 12, 0)
    assert calc.is_working_moment(dt_utc) is False


# ---------------------------------------------------------------------------
# elapsed_business_hours tests
# ---------------------------------------------------------------------------


def test_elapsed_business_hours_same_day():
    """From Mon 2026-01-05 09:00 to Mon 2026-01-05 13:00 -> 4 business hours."""
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    start_utc = _local_to_utc(2026, 1, 5, 9, 0)
    end_utc = _local_to_utc(2026, 1, 5, 13, 0)
    result = calc.elapsed_business_hours(start_utc, end_utc)

    assert result == pytest.approx(4.0)


def test_elapsed_business_hours_across_weekend():
    """
    From Fri 2026-01-09 16:00 to Mon 2026-01-12 11:00.
    2h (Fri 16:00-18:00) + 2h (Mon 09:00-11:00) = 4h.
    """
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    cal = _make_calendar()
    calc = BusinessHoursCalculator(cal)

    start_utc = _local_to_utc(2026, 1, 9, 16, 0)
    end_utc = _local_to_utc(2026, 1, 12, 11, 0)
    result = calc.elapsed_business_hours(start_utc, end_utc)

    assert result == pytest.approx(4.0)
