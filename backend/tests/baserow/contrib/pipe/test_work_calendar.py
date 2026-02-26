"""
Tests for the WorkCalendar model.

Verifies CRUD operations, field defaults, custom config, and the
OneToOne constraint enforcing one calendar per pipe.
"""
import pytest
from django.db import IntegrityError

from baserow.contrib.pipe.models import Pipe, WorkCalendar
from datetime import time as dtime


def _create_pipe(data_fixture):
    """Helper: create a Pipe application for tests."""
    user = data_fixture.create_user()
    workspace = data_fixture.create_workspace(user=user)
    return Pipe.objects.create(workspace=workspace, name="Test Pipe", order=1)


@pytest.mark.django_db
def test_work_calendar_creation(data_fixture):
    """WorkCalendar created for a Pipe should have correct defaults."""
    pipe = _create_pipe(data_fixture)

    calendar = WorkCalendar.objects.create(pipe=pipe)

    assert calendar.pk is not None
    assert calendar.pipe_id == pipe.id
    assert calendar.timezone == "America/Sao_Paulo"
    assert calendar.work_start == dtime(9, 0)
    assert calendar.work_end == dtime(18, 0)
    assert calendar.working_days == [0, 1, 2, 3, 4]
    assert calendar.state_subdiv == "SP"
    assert calendar.custom_holidays == []


@pytest.mark.django_db
def test_work_calendar_custom_config(data_fixture):
    """WorkCalendar can be created with non-default timezone, hours, days, and state."""
    pipe = _create_pipe(data_fixture)

    calendar = WorkCalendar.objects.create(
        pipe=pipe,
        timezone="America/Manaus",
        work_start=dtime(8, 0),
        work_end=dtime(17, 0),
        working_days=[0, 1, 2, 3, 4, 5],
        state_subdiv="AM",
    )

    assert calendar.timezone == "America/Manaus"
    assert calendar.work_start == dtime(8, 0)
    assert calendar.work_end == dtime(17, 0)
    assert calendar.working_days == [0, 1, 2, 3, 4, 5]
    assert calendar.state_subdiv == "AM"


@pytest.mark.django_db
def test_work_calendar_custom_holidays(data_fixture):
    """WorkCalendar stores and retrieves custom holidays JSON correctly."""
    pipe = _create_pipe(data_fixture)

    custom = [{"date": "2026-06-19", "name": "Municipal holiday"}]
    calendar = WorkCalendar.objects.create(pipe=pipe, custom_holidays=custom)

    # Refresh from DB to ensure JSON round-trip
    calendar.refresh_from_db()

    assert calendar.custom_holidays == custom
    assert calendar.custom_holidays[0]["date"] == "2026-06-19"
    assert calendar.custom_holidays[0]["name"] == "Municipal holiday"


@pytest.mark.django_db
def test_work_calendar_one_to_one_constraint(data_fixture):
    """Creating two WorkCalendars for the same Pipe raises IntegrityError."""
    pipe = _create_pipe(data_fixture)

    WorkCalendar.objects.create(pipe=pipe)

    with pytest.raises(IntegrityError):
        WorkCalendar.objects.create(pipe=pipe)
