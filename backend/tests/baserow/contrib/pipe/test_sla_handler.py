"""
Unit tests for SLAHandler service.

Uses mocks for Card, Phase, Pipe, and WorkCalendar to isolate SLAHandler logic
from Phase 2 model dependencies.

Tests cover:
- initialize_deadlines: card creation with phase-only, pipe-only, both, no policy, no calendar
- reset_phase_deadline: forward/backward moves, no phase limit
- freeze_sla: terminal phase freezes deadlines
- run_sla_sweep: bulk UPDATE with expired > late priority, skipping terminal phase cards
"""
import pytest
from datetime import datetime, timezone as dt_timezone
from unittest.mock import MagicMock, patch, call

from django.utils import timezone


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _utc(year, month, day, hour=10, minute=0):
    """Return an aware UTC datetime for test assertions."""
    return datetime(year, month, day, hour, minute, tzinfo=dt_timezone.utc)


def _make_pipe(phase_limit=None, pipe_limit=None, has_policy=True, has_calendar=True):
    """
    Build a mock Pipe with optional SLAPolicy and WorkCalendar.
    """
    pipe = MagicMock()

    if has_policy:
        policy = MagicMock()
        policy.phase_limit_hours = phase_limit
        policy.pipe_limit_hours = pipe_limit
        pipe.sla_policy = policy
    else:
        # Simulate RelatedObjectDoesNotExist when there is no SLAPolicy
        pipe.sla_policy  # access to ensure attribute exists on MagicMock
        type(pipe).sla_policy = property(
            lambda self: (_ for _ in ()).throw(
                type(pipe).__class__.DoesNotExist()
                if False
                else _RelatedObjectDoesNotExist("no policy")
            )
        )

    if has_calendar:
        calendar = MagicMock()
        pipe.work_calendar = calendar
    else:
        type(pipe).work_calendar = property(
            lambda self: (_ for _ in ()).throw(
                _RelatedObjectDoesNotExist("no calendar")
            )
        )

    return pipe


class _RelatedObjectDoesNotExist(Exception):
    """Simulate Django's RelatedObjectDoesNotExist exception."""
    pass


def _make_card(pipe, phase_is_done=False):
    """Build a mock Card with a current_phase."""
    card = MagicMock()
    card.pipe = pipe
    card.current_phase = MagicMock()
    card.current_phase.is_done_phase = phase_is_done
    card.sla_status = "on_time"
    card.sla_phase_deadline = None
    card.sla_pipe_deadline = None
    card.sla_phase_entered_at = None
    return card


# ---------------------------------------------------------------------------
# Patched SLAHandler._get_policy and ._get_calculator helpers
# ---------------------------------------------------------------------------

def _patch_handler(phase_limit=None, pipe_limit=None, has_policy=True, has_calendar=True,
                   now_utc=None):
    """
    Return context managers that patch SLAHandler._get_policy,
    _get_calculator, and timezone.now.
    """
    from baserow.contrib.pipe.services.sla import SLAHandler
    from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator

    if now_utc is None:
        now_utc = _utc(2026, 3, 1, 10, 0)  # Monday 10:00 UTC (working time)

    policy = None
    if has_policy:
        policy = MagicMock()
        policy.phase_limit_hours = phase_limit
        policy.pipe_limit_hours = pipe_limit

    calc = None
    if has_calendar:
        calc = MagicMock(spec=BusinessHoursCalculator)
        # Default: add_business_hours returns a fixed deadline
        def fake_add(start, hours):
            # Return a predictable deadline: start + hours as simple offset
            from datetime import timedelta
            return start + timedelta(hours=hours)
        calc.add_business_hours.side_effect = fake_add

    return policy, calc, now_utc


# ---------------------------------------------------------------------------
# Task 1: Deadline initialization
# ---------------------------------------------------------------------------

class TestInitializeDeadlines:
    """Tests for SLAHandler.initialize_deadlines()"""

    def test_initialize_deadlines_phase_only(self):
        """Phase limit set, no pipe limit. Phase deadline computed, pipe deadline None."""
        from baserow.contrib.pipe.services.sla import SLAHandler

        policy, calc, now = _patch_handler(phase_limit=8, pipe_limit=None)
        card = MagicMock()

        with patch.object(SLAHandler, '_get_policy', return_value=policy), \
             patch.object(SLAHandler, '_get_calculator', return_value=calc), \
             patch('baserow.contrib.pipe.services.sla.timezone') as mock_tz:
            mock_tz.now.return_value = now

            SLAHandler.initialize_deadlines(card)

        calc.add_business_hours.assert_called_once_with(now, 8)
        assert card.sla_phase_entered_at == now
        assert card.sla_status == "on_time"
        assert card.sla_pipe_deadline is None
        card.save.assert_called_once()

    def test_initialize_deadlines_pipe_only(self):
        """Pipe limit set, no phase limit. Pipe deadline computed, phase deadline None."""
        from baserow.contrib.pipe.services.sla import SLAHandler

        policy, calc, now = _patch_handler(phase_limit=None, pipe_limit=48)
        card = MagicMock()
        card.sla_phase_deadline = None

        with patch.object(SLAHandler, '_get_policy', return_value=policy), \
             patch.object(SLAHandler, '_get_calculator', return_value=calc), \
             patch('baserow.contrib.pipe.services.sla.timezone') as mock_tz:
            mock_tz.now.return_value = now

            SLAHandler.initialize_deadlines(card)

        calc.add_business_hours.assert_called_once_with(now, 48)
        assert card.sla_phase_entered_at == now
        assert card.sla_status == "on_time"
        card.save.assert_called_once()

    def test_initialize_deadlines_both(self):
        """Both limits set. Both deadlines computed via BusinessHoursCalculator."""
        from baserow.contrib.pipe.services.sla import SLAHandler

        policy, calc, now = _patch_handler(phase_limit=8, pipe_limit=48)
        card = MagicMock()

        with patch.object(SLAHandler, '_get_policy', return_value=policy), \
             patch.object(SLAHandler, '_get_calculator', return_value=calc), \
             patch('baserow.contrib.pipe.services.sla.timezone') as mock_tz:
            mock_tz.now.return_value = now

            SLAHandler.initialize_deadlines(card)

        assert calc.add_business_hours.call_count == 2
        calls = calc.add_business_hours.call_args_list
        assert call(now, 8) in calls
        assert call(now, 48) in calls
        assert card.sla_phase_entered_at == now
        assert card.sla_status == "on_time"
        card.save.assert_called_once()

    def test_initialize_deadlines_no_policy(self):
        """No SLAPolicy on pipe. SLA fields remain unchanged (graceful no-op)."""
        from baserow.contrib.pipe.services.sla import SLAHandler

        card = MagicMock()

        with patch.object(SLAHandler, '_get_policy', return_value=None):
            SLAHandler.initialize_deadlines(card)

        # No save call — nothing was set
        card.save.assert_not_called()

    def test_initialize_deadlines_no_calendar(self):
        """SLAPolicy exists but no WorkCalendar. Deadlines cannot be computed — no-op."""
        from baserow.contrib.pipe.services.sla import SLAHandler

        policy, _, now = _patch_handler(phase_limit=8, has_calendar=False)
        card = MagicMock()

        with patch.object(SLAHandler, '_get_policy', return_value=policy), \
             patch.object(SLAHandler, '_get_calculator', return_value=None):
            SLAHandler.initialize_deadlines(card)

        card.save.assert_not_called()


# ---------------------------------------------------------------------------
# Task 2: Phase transition
# ---------------------------------------------------------------------------

class TestResetPhaseDeadline:
    """Tests for SLAHandler.reset_phase_deadline()"""

    def test_reset_phase_deadline_forward_move(self):
        """Forward move: phase deadline recalculated, sla_phase_entered_at updated."""
        from baserow.contrib.pipe.services.sla import SLAHandler

        policy, calc, now = _patch_handler(phase_limit=8)
        card = MagicMock()
        card.sla_status = "on_time"

        with patch.object(SLAHandler, '_get_policy', return_value=policy), \
             patch.object(SLAHandler, '_get_calculator', return_value=calc), \
             patch('baserow.contrib.pipe.services.sla.timezone') as mock_tz:
            mock_tz.now.return_value = now

            SLAHandler.reset_phase_deadline(card)

        calc.add_business_hours.assert_called_once_with(now, 8)
        assert card.sla_phase_entered_at == now
        card.save.assert_called_once()
        save_fields = card.save.call_args[1].get('update_fields', [])
        assert 'sla_phase_deadline' in save_fields
        assert 'sla_phase_entered_at' in save_fields

    def test_reset_phase_deadline_backward_move(self):
        """Backward move: phase timer resets (fresh start). Same as forward move."""
        from baserow.contrib.pipe.services.sla import SLAHandler

        policy, calc, now = _patch_handler(phase_limit=8)
        card = MagicMock()
        card.sla_status = "late"  # was late in previous phase

        with patch.object(SLAHandler, '_get_policy', return_value=policy), \
             patch.object(SLAHandler, '_get_calculator', return_value=calc), \
             patch('baserow.contrib.pipe.services.sla.timezone') as mock_tz:
            mock_tz.now.return_value = now

            SLAHandler.reset_phase_deadline(card)

        calc.add_business_hours.assert_called_once_with(now, 8)
        assert card.sla_phase_entered_at == now
        # Late status should be reset to on_time after phase reset
        assert card.sla_status == "on_time"
        card.save.assert_called_once()

    def test_reset_no_phase_limit(self):
        """No phase limit: sla_phase_deadline set to None, pipe deadline unchanged."""
        from baserow.contrib.pipe.services.sla import SLAHandler

        policy, calc, now = _patch_handler(phase_limit=None, pipe_limit=48)
        card = MagicMock()
        original_pipe_deadline = _utc(2026, 4, 1, 10)
        card.sla_pipe_deadline = original_pipe_deadline
        card.sla_status = "on_time"

        with patch.object(SLAHandler, '_get_policy', return_value=policy), \
             patch.object(SLAHandler, '_get_calculator', return_value=calc), \
             patch('baserow.contrib.pipe.services.sla.timezone') as mock_tz:
            mock_tz.now.return_value = now

            SLAHandler.reset_phase_deadline(card)

        assert card.sla_phase_deadline is None
        # Pipe deadline should NOT be changed by reset_phase_deadline
        assert card.sla_pipe_deadline == original_pipe_deadline
        card.save.assert_called_once()


# ---------------------------------------------------------------------------
# Task 3: Terminal phase freeze
# ---------------------------------------------------------------------------

class TestFreezeSLA:
    """Tests for SLAHandler.freeze_sla()"""

    def test_freeze_sla_at_terminal_phase(self):
        """freeze_sla nullifies both deadlines but does NOT change sla_status."""
        from baserow.contrib.pipe.services.sla import SLAHandler

        card = MagicMock()
        card.sla_status = "late"
        card.sla_phase_deadline = _utc(2026, 3, 10, 12)
        card.sla_pipe_deadline = _utc(2026, 3, 15, 12)

        SLAHandler.freeze_sla(card)

        assert card.sla_phase_deadline is None
        assert card.sla_pipe_deadline is None
        # Status must be frozen at its current value
        assert card.sla_status == "late"
        card.save.assert_called_once()
        save_fields = card.save.call_args[1].get('update_fields', [])
        assert 'sla_phase_deadline' in save_fields
        assert 'sla_pipe_deadline' in save_fields


# ---------------------------------------------------------------------------
# Task 4: Bulk sweep
# ---------------------------------------------------------------------------

class TestRunSLASweep:
    """Tests for SLAHandler.run_sla_sweep() using Django ORM."""

    @pytest.mark.django_db
    def test_sweep_marks_late(self, data_fixture):
        """Card with expired phase deadline and on_time status → updated to late."""
        from baserow.contrib.pipe.models import Card, Phase, Pipe, SLAPolicy
        from baserow.contrib.pipe.services.sla import SLAHandler

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = Pipe.objects.create(workspace=workspace, name="Sweep Pipe", order=1)
        phase = Phase.objects.create(pipe=pipe, name="Active", order=1, is_done_phase=False)

        past_deadline = _utc(2026, 1, 1, 9)  # well in the past
        card = Card.objects.create(
            pipe=pipe,
            current_phase=phase,
            card_number=1,
            created_by=user,
            sla_status="on_time",
            sla_phase_deadline=past_deadline,
        )

        SLAHandler.run_sla_sweep()

        card.refresh_from_db()
        assert card.sla_status == "late"

    @pytest.mark.django_db
    def test_sweep_marks_expired(self, data_fixture):
        """Card with expired pipe deadline → updated to expired."""
        from baserow.contrib.pipe.models import Card, Phase, Pipe
        from baserow.contrib.pipe.services.sla import SLAHandler

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = Pipe.objects.create(workspace=workspace, name="Sweep Pipe 2", order=1)
        phase = Phase.objects.create(pipe=pipe, name="Active", order=1, is_done_phase=False)

        past_deadline = _utc(2026, 1, 1, 9)
        card = Card.objects.create(
            pipe=pipe,
            current_phase=phase,
            card_number=1,
            created_by=user,
            sla_status="on_time",
            sla_pipe_deadline=past_deadline,
        )

        SLAHandler.run_sla_sweep()

        card.refresh_from_db()
        assert card.sla_status == "expired"

    @pytest.mark.django_db
    def test_sweep_skips_terminal_phase(self, data_fixture):
        """Card in done phase is NOT updated even if deadline passed."""
        from baserow.contrib.pipe.models import Card, Phase, Pipe
        from baserow.contrib.pipe.services.sla import SLAHandler

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = Pipe.objects.create(workspace=workspace, name="Sweep Pipe 3", order=1)
        done_phase = Phase.objects.create(pipe=pipe, name="Done", order=2, is_done_phase=True)

        past_deadline = _utc(2026, 1, 1, 9)
        card = Card.objects.create(
            pipe=pipe,
            current_phase=done_phase,
            card_number=1,
            created_by=user,
            sla_status="on_time",
            sla_phase_deadline=past_deadline,
        )

        SLAHandler.run_sla_sweep()

        card.refresh_from_db()
        assert card.sla_status == "on_time"  # unchanged

    @pytest.mark.django_db
    def test_sweep_expired_priority_over_late(self, data_fixture):
        """Card is both phase-late and pipe-expired → final status is expired."""
        from baserow.contrib.pipe.models import Card, Phase, Pipe
        from baserow.contrib.pipe.services.sla import SLAHandler

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = Pipe.objects.create(workspace=workspace, name="Sweep Pipe 4", order=1)
        phase = Phase.objects.create(pipe=pipe, name="Active", order=1, is_done_phase=False)

        past = _utc(2026, 1, 1, 9)
        card = Card.objects.create(
            pipe=pipe,
            current_phase=phase,
            card_number=1,
            created_by=user,
            sla_status="on_time",
            sla_phase_deadline=past,
            sla_pipe_deadline=past,
        )

        SLAHandler.run_sla_sweep()

        card.refresh_from_db()
        assert card.sla_status == "expired"
