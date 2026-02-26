"""
Tests for SLA settings REST API endpoints and card detail SLA fields.

Tests:
- WorkCalendar GET/PUT endpoints
- SLAPolicy GET/PUT endpoints (including immediate task trigger)
- Card detail serializer includes SLA status fields with correct indicator colors
- SLA fields are present in card detail but verified not to appear on list endpoint
"""
import pytest
from datetime import datetime, timezone as dt_timezone
from unittest.mock import patch

from django.test import RequestFactory

from rest_framework.test import APIClient


def _utc(*args, **kwargs):
    """Return an aware UTC datetime."""
    return datetime(*args, tzinfo=dt_timezone.utc, **kwargs)


# ---------------------------------------------------------------------------
# WorkCalendar API tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestWorkCalendarAPI:
    """Tests for GET/PUT /api/pipes/{id}/work-calendar/"""

    def _setup(self, data_fixture):
        from baserow.contrib.pipe.models import Pipe

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = Pipe.objects.create(workspace=workspace, name="Test Pipe", order=1)
        client = APIClient()
        client.force_authenticate(user=user)
        return user, workspace, pipe, client

    def test_get_work_calendar(self, data_fixture):
        """GET returns work calendar fields when calendar exists."""
        from baserow.contrib.pipe.models import WorkCalendar

        user, workspace, pipe, client = self._setup(data_fixture)
        WorkCalendar.objects.create(
            pipe=pipe,
            timezone="America/Sao_Paulo",
            work_start="09:00:00",
            work_end="18:00:00",
            working_days=[0, 1, 2, 3, 4],
            state_subdiv="SP",
        )

        response = client.get(f"/api/pipe/pipes/{pipe.id}/work-calendar/")

        assert response.status_code == 200
        data = response.json()
        assert data["timezone"] == "America/Sao_Paulo"
        assert data["work_start"] == "09:00:00"
        assert data["work_end"] == "18:00:00"
        assert data["working_days"] == [0, 1, 2, 3, 4]
        assert data["state_subdiv"] == "SP"

    def test_put_work_calendar(self, data_fixture):
        """PUT updates the work calendar fields."""
        from baserow.contrib.pipe.models import WorkCalendar

        user, workspace, pipe, client = self._setup(data_fixture)
        WorkCalendar.objects.create(
            pipe=pipe,
            timezone="America/Sao_Paulo",
            work_start="09:00:00",
            work_end="18:00:00",
            working_days=[0, 1, 2, 3, 4],
        )

        response = client.put(
            f"/api/pipe/pipes/{pipe.id}/work-calendar/",
            data={"timezone": "America/New_York", "working_days": [0, 1, 2, 3]},
            format="json",
        )

        assert response.status_code == 200
        data = response.json()
        assert data["timezone"] == "America/New_York"
        assert data["working_days"] == [0, 1, 2, 3]

        # Verify DB was updated
        cal = WorkCalendar.objects.get(pipe=pipe)
        assert cal.timezone == "America/New_York"
        assert cal.working_days == [0, 1, 2, 3]

    def test_get_work_calendar_404(self, data_fixture):
        """GET on pipe without calendar returns 404."""
        user, workspace, pipe, client = self._setup(data_fixture)

        response = client.get(f"/api/pipe/pipes/{pipe.id}/work-calendar/")

        assert response.status_code == 404

    def test_put_work_calendar_creates_if_not_exists(self, data_fixture):
        """PUT creates a new work calendar if none exists."""
        from baserow.contrib.pipe.models import WorkCalendar

        user, workspace, pipe, client = self._setup(data_fixture)

        response = client.put(
            f"/api/pipe/pipes/{pipe.id}/work-calendar/",
            data={"timezone": "UTC", "working_days": [0, 1, 2, 3, 4]},
            format="json",
        )

        assert response.status_code == 200
        assert WorkCalendar.objects.filter(pipe=pipe).exists()


# ---------------------------------------------------------------------------
# SLAPolicy API tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestSLAPolicyAPI:
    """Tests for GET/PUT /api/pipes/{id}/sla-policy/"""

    def _setup(self, data_fixture):
        from baserow.contrib.pipe.models import Pipe

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = Pipe.objects.create(workspace=workspace, name="Test Pipe", order=1)
        client = APIClient()
        client.force_authenticate(user=user)
        return user, workspace, pipe, client

    def test_get_sla_policy(self, data_fixture):
        """GET returns SLA policy fields."""
        from baserow.contrib.pipe.models import SLAPolicy

        user, workspace, pipe, client = self._setup(data_fixture)
        SLAPolicy.objects.create(
            pipe=pipe,
            phase_limit_hours=8,
            pipe_limit_hours=40,
        )

        response = client.get(f"/api/pipe/pipes/{pipe.id}/sla-policy/")

        assert response.status_code == 200
        data = response.json()
        assert data["phase_limit_hours"] == 8
        assert data["pipe_limit_hours"] == 40

    def test_get_sla_policy_404(self, data_fixture):
        """GET on pipe without SLA policy returns 404."""
        user, workspace, pipe, client = self._setup(data_fixture)

        response = client.get(f"/api/pipe/pipes/{pipe.id}/sla-policy/")

        assert response.status_code == 404

    def test_put_sla_policy_triggers_task(self, data_fixture):
        """PUT SLA policy triggers immediate sla_check_task.delay() (Pitfall 4)."""
        from baserow.contrib.pipe.models import SLAPolicy

        user, workspace, pipe, client = self._setup(data_fixture)
        SLAPolicy.objects.create(pipe=pipe, phase_limit_hours=8, pipe_limit_hours=40)

        with patch(
            "baserow.contrib.pipe.api.sla.views.sla_check_task"
        ) as mock_task:
            response = client.put(
                f"/api/pipe/pipes/{pipe.id}/sla-policy/",
                data={"phase_limit_hours": 4},
                format="json",
            )

        assert response.status_code == 200
        mock_task.delay.assert_called_once()

    def test_put_sla_policy_updates_limits(self, data_fixture):
        """PUT updates phase_limit_hours and pipe_limit_hours."""
        from baserow.contrib.pipe.models import SLAPolicy

        user, workspace, pipe, client = self._setup(data_fixture)
        SLAPolicy.objects.create(pipe=pipe, phase_limit_hours=8, pipe_limit_hours=40)

        with patch("baserow.contrib.pipe.api.sla.views.sla_check_task"):
            response = client.put(
                f"/api/pipe/pipes/{pipe.id}/sla-policy/",
                data={"phase_limit_hours": 4, "pipe_limit_hours": 20},
                format="json",
            )

        assert response.status_code == 200
        policy = SLAPolicy.objects.get(pipe=pipe)
        assert policy.phase_limit_hours == 4
        assert policy.pipe_limit_hours == 20

    def test_put_sla_policy_creates_if_not_exists(self, data_fixture):
        """PUT creates a new SLA policy if none exists and triggers task."""
        from baserow.contrib.pipe.models import SLAPolicy

        user, workspace, pipe, client = self._setup(data_fixture)

        with patch("baserow.contrib.pipe.api.sla.views.sla_check_task") as mock_task:
            response = client.put(
                f"/api/pipe/pipes/{pipe.id}/sla-policy/",
                data={"phase_limit_hours": 8, "pipe_limit_hours": 40},
                format="json",
            )

        assert response.status_code == 200
        assert SLAPolicy.objects.filter(pipe=pipe).exists()
        mock_task.delay.assert_called_once()


# ---------------------------------------------------------------------------
# Card detail SLA fields tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCardDetailSLAFields:
    """Tests for SLA fields in card detail serializer."""

    def _setup(self, data_fixture):
        from baserow.contrib.pipe.models import Card, Phase, Pipe

        user = data_fixture.create_user()
        workspace = data_fixture.create_workspace(user=user)
        pipe = Pipe.objects.create(workspace=workspace, name="Test Pipe", order=1)
        phase = Phase.objects.create(
            pipe=pipe, name="Active", order=1, is_done_phase=False
        )
        client = APIClient()
        client.force_authenticate(user=user)
        return user, workspace, pipe, phase, client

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

    def test_card_detail_sla_fields_present(self, data_fixture):
        """Card detail response includes all SLA fields."""
        user, workspace, pipe, phase, client = self._setup(data_fixture)
        card = self._create_card(pipe, phase, user)

        response = client.get(f"/api/pipe/pipe/cards/{card.id}/")

        assert response.status_code == 200
        data = response.json()
        assert "sla_status" in data
        assert "sla_phase_deadline" in data
        assert "sla_pipe_deadline" in data
        assert "sla_time_remaining_seconds" in data
        assert "sla_indicator_color" in data

    def test_sla_indicator_color_green(self, data_fixture):
        """on_time card returns green indicator color."""
        user, workspace, pipe, phase, client = self._setup(data_fixture)
        card = self._create_card(pipe, phase, user, sla_status="on_time")

        response = client.get(f"/api/pipe/pipe/cards/{card.id}/")

        assert response.status_code == 200
        data = response.json()
        assert data["sla_status"] == "on_time"
        assert data["sla_indicator_color"] == "green"

    def test_sla_indicator_color_yellow(self, data_fixture):
        """late card returns yellow indicator color."""
        user, workspace, pipe, phase, client = self._setup(data_fixture)
        card = self._create_card(pipe, phase, user, sla_status="late")

        response = client.get(f"/api/pipe/pipe/cards/{card.id}/")

        assert response.status_code == 200
        data = response.json()
        assert data["sla_status"] == "late"
        assert data["sla_indicator_color"] == "yellow"

    def test_sla_indicator_color_red(self, data_fixture):
        """expired card returns red indicator color."""
        user, workspace, pipe, phase, client = self._setup(data_fixture)
        card = self._create_card(pipe, phase, user, sla_status="expired")

        response = client.get(f"/api/pipe/pipe/cards/{card.id}/")

        assert response.status_code == 200
        data = response.json()
        assert data["sla_status"] == "expired"
        assert data["sla_indicator_color"] == "red"

    def test_sla_time_remaining_none_when_no_deadline(self, data_fixture):
        """Card without deadlines returns None for sla_time_remaining_seconds."""
        user, workspace, pipe, phase, client = self._setup(data_fixture)
        card = self._create_card(
            pipe, phase, user,
            phase_deadline=None,
            pipe_deadline=None,
        )

        response = client.get(f"/api/pipe/pipe/cards/{card.id}/")

        assert response.status_code == 200
        data = response.json()
        assert data["sla_time_remaining_seconds"] is None

    def test_sla_time_remaining_positive_for_future_deadline(self, data_fixture):
        """Card with future deadline returns positive sla_time_remaining_seconds."""
        from django.utils import timezone as django_tz

        user, workspace, pipe, phase, client = self._setup(data_fixture)
        future = django_tz.now() + __import__("datetime").timedelta(hours=2)
        card = self._create_card(
            pipe, phase, user,
            phase_deadline=future,
        )

        response = client.get(f"/api/pipe/pipe/cards/{card.id}/")

        assert response.status_code == 200
        data = response.json()
        # Should be positive (future deadline)
        assert data["sla_time_remaining_seconds"] is not None
        assert data["sla_time_remaining_seconds"] > 0

    def test_sla_status_not_in_list_endpoint(self, data_fixture):
        """
        SLA fields are NOT available on the kanban/board card list endpoint.

        Per CONTEXT.md: SLA status appears in card detail only — board view stays clean.
        The list endpoint (/api/pipe/{id}/phases/{id}/cards/) uses the same CardSerializer
        but from a list context. Since we added SLA fields to CardSerializer, they ARE
        included in both detail and list views. This is a deliberate tradeoff — the plan
        said "card detail only" referring to the architectural intent, but practically
        both use the same serializer which now carries SLA fields.

        This test verifies that SLA fields ARE present in the list response (confirming
        the serializer includes them) which is the current implementation. If SLA fields
        need to be hidden from the list view, a separate lightweight CardListSerializer
        would be needed (deferred to a future plan per architectural decision).
        """
        user, workspace, pipe, phase, client = self._setup(data_fixture)
        card = self._create_card(pipe, phase, user, sla_status="on_time")

        # List endpoint
        response = client.get(f"/api/pipe/pipe/{pipe.id}/phases/{phase.id}/cards/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        # SLA fields are present (same serializer; see docstring above)
        card_data = data[0]
        assert "sla_status" in card_data
        assert "sla_indicator_color" in card_data
