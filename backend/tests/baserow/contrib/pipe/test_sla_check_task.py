"""
Tests for sla_check_task Celery periodic task.

Verifies:
- Task is registered as a Celery Singleton on the pipe_sla queue
- Task calls SLAHandler.run_sla_sweep() when invoked
- Integration: sweep correctly marks cards late/expired and skips done-phase cards
"""
import pytest
from datetime import datetime, timezone as dt_timezone
from unittest.mock import MagicMock, patch, call

from celery_singleton import Singleton


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _utc(*args, **kwargs):
    """Return an aware UTC datetime for test assertions."""
    return datetime(*args, tzinfo=dt_timezone.utc, **kwargs)


# ---------------------------------------------------------------------------
# Task metadata tests (no DB required)
# ---------------------------------------------------------------------------

class TestSlaCheckTaskMetadata:
    """Verify task registration attributes."""

    def test_sla_check_task_is_singleton(self):
        """Task base class is Singleton to prevent duplicate runs."""
        from baserow.contrib.pipe.tasks import sla_check_task

        # Celery tasks are PromiseProxy objects until resolved.
        # _get_current_object() returns the real task class.
        resolved = sla_check_task._get_current_object()
        assert issubclass(type(resolved), Singleton)

    def test_sla_check_task_queue_is_pipe_sla(self):
        """Task must be routed to the pipe_sla queue."""
        from baserow.contrib.pipe.tasks import sla_check_task

        assert sla_check_task.queue == "pipe_sla"

    def test_sla_check_task_raise_on_duplicate_false(self):
        """Duplicate invocations must be silently dropped, not raise."""
        from baserow.contrib.pipe.tasks import sla_check_task

        assert sla_check_task.raise_on_duplicate is False

    def test_sla_check_task_calls_run_sla_sweep(self):
        """Task body calls SLAHandler.run_sla_sweep() exactly once."""
        from baserow.contrib.pipe.tasks import sla_check_task

        with patch(
            "baserow.contrib.pipe.services.sla.SLAHandler.run_sla_sweep"
        ) as mock_sweep:
            # Call the underlying function directly (bypass Celery dispatch)
            sla_check_task.run()
            mock_sweep.assert_called_once_with()


# ---------------------------------------------------------------------------
# Integration tests using mocked Card queryset
# (Phase 2 models exist; these use real DB via pytest-django @pytest.mark.django_db)
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestSlaCheckTaskIntegration:
    """Integration tests calling sla_check_task() with real DB models."""

    def _create_pipe_with_sla(self, workspace):
        """Create a Pipe + WorkCalendar + SLAPolicy via DB factories."""
        from baserow.contrib.pipe.models import Pipe, WorkCalendar, SLAPolicy

        pipe = Pipe.objects.create(
            name="Test Pipe",
            workspace=workspace,
            order=1,
        )
        WorkCalendar.objects.create(
            pipe=pipe,
            timezone="UTC",
            work_start="09:00:00",
            work_end="18:00:00",
            working_days=[0, 1, 2, 3, 4],
        )
        SLAPolicy.objects.create(
            pipe=pipe,
            phase_limit_hours=8,
            pipe_limit_hours=40,
        )
        return pipe

    def _create_phase(self, pipe, is_done=False):
        from baserow.contrib.pipe.models import Phase

        return Phase.objects.create(
            pipe=pipe,
            name="Test Phase",
            is_done_phase=is_done,
            order=1,
        )

    def _create_card(self, pipe, phase, user, sla_status="on_time",
                     phase_deadline=None, pipe_deadline=None):
        from baserow.contrib.pipe.models import Card

        card = Card.objects.create(
            pipe=pipe,
            current_phase=phase,
            card_number=pipe.next_card_number,
            created_by=user,
            data={},
            sla_status=sla_status,
            sla_phase_deadline=phase_deadline,
            sla_pipe_deadline=pipe_deadline,
        )
        pipe.next_card_number += 1
        pipe.save(update_fields=["next_card_number"])
        return card

    def test_sweep_marks_card_late(self, data_fixture):
        """Card with expired phase deadline and on_time status becomes late."""
        from baserow.contrib.pipe.tasks import sla_check_task

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = self._create_pipe_with_sla(workspace)
        phase = self._create_phase(pipe, is_done=False)

        past = _utc(2020, 1, 1, 10, 0)  # Far in the past
        card = self._create_card(
            pipe, phase, user,
            sla_status="on_time",
            phase_deadline=past,
            pipe_deadline=None,
        )

        sla_check_task.run()

        card.refresh_from_db()
        assert card.sla_status == "late"

    def test_sweep_marks_card_expired(self, data_fixture):
        """Card with expired pipe deadline and on_time status becomes expired."""
        from baserow.contrib.pipe.tasks import sla_check_task

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = self._create_pipe_with_sla(workspace)
        phase = self._create_phase(pipe, is_done=False)

        past = _utc(2020, 1, 1, 10, 0)
        card = self._create_card(
            pipe, phase, user,
            sla_status="on_time",
            phase_deadline=None,
            pipe_deadline=past,
        )

        sla_check_task.run()

        card.refresh_from_db()
        assert card.sla_status == "expired"

    def test_sweep_expired_overrides_late(self, data_fixture):
        """Card with both deadlines in the past becomes expired (not late)."""
        from baserow.contrib.pipe.tasks import sla_check_task

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = self._create_pipe_with_sla(workspace)
        phase = self._create_phase(pipe, is_done=False)

        past = _utc(2020, 1, 1, 10, 0)
        card = self._create_card(
            pipe, phase, user,
            sla_status="on_time",
            phase_deadline=past,
            pipe_deadline=past,
        )

        sla_check_task.run()

        card.refresh_from_db()
        assert card.sla_status == "expired"

    def test_sweep_skips_done_phase_cards(self, data_fixture):
        """Card in a done phase keeps its status unchanged after sweep."""
        from baserow.contrib.pipe.tasks import sla_check_task

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = self._create_pipe_with_sla(workspace)
        done_phase = self._create_phase(pipe, is_done=True)

        past = _utc(2020, 1, 1, 10, 0)
        card = self._create_card(
            pipe, done_phase, user,
            sla_status="on_time",
            phase_deadline=past,
            pipe_deadline=past,
        )

        sla_check_task.run()

        card.refresh_from_db()
        # Done-phase cards are excluded from sweep — status stays on_time
        assert card.sla_status == "on_time"
