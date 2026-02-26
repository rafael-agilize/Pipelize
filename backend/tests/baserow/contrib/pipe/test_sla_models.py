"""
Tests for the SLAPolicy model and Card SLA fields.

Verifies:
- SLAPolicy with phase-only, pipe-only, both, and neither limits
- OneToOne constraint (one SLAPolicy per Pipe)
- Card model has the four SLA tracking fields with correct defaults
"""
import pytest
from django.db import IntegrityError

from baserow.contrib.pipe.models import Card, Phase, Pipe, SLAPolicy


def _create_pipe(data_fixture):
    """Helper: create a Pipe application for tests."""
    user = data_fixture.create_user()
    workspace = data_fixture.create_workspace(user=user)
    return Pipe.objects.create(workspace=workspace, name="Test Pipe", order=1)


def _create_phase(pipe, name="Backlog", is_done=False):
    """Helper: create a Phase for a Pipe."""
    return Phase.objects.create(pipe=pipe, name=name, order=1, is_done_phase=is_done)


def _create_card(pipe, phase, user):
    """Helper: create a Card for tests."""
    return Card.objects.create(
        pipe=pipe,
        current_phase=phase,
        card_number=1,
        created_by=user,
    )


@pytest.mark.django_db
def test_sla_policy_phase_limit(data_fixture):
    """SLAPolicy created with phase_limit_hours=8 persists and retrieves correctly."""
    pipe = _create_pipe(data_fixture)

    policy = SLAPolicy.objects.create(pipe=pipe, phase_limit_hours=8)

    policy.refresh_from_db()
    assert policy.pk is not None
    assert policy.pipe_id == pipe.id
    assert policy.phase_limit_hours == 8
    assert policy.pipe_limit_hours is None


@pytest.mark.django_db
def test_sla_policy_pipe_limit(data_fixture):
    """SLAPolicy created with pipe_limit_hours=48 persists and retrieves correctly."""
    pipe = _create_pipe(data_fixture)

    policy = SLAPolicy.objects.create(pipe=pipe, pipe_limit_hours=48)

    policy.refresh_from_db()
    assert policy.pk is not None
    assert policy.pipe_limit_hours == 48
    assert policy.phase_limit_hours is None


@pytest.mark.django_db
def test_sla_policy_both_limits(data_fixture):
    """SLAPolicy with both limits set persists both values."""
    pipe = _create_pipe(data_fixture)

    policy = SLAPolicy.objects.create(pipe=pipe, phase_limit_hours=8, pipe_limit_hours=48)

    policy.refresh_from_db()
    assert policy.phase_limit_hours == 8
    assert policy.pipe_limit_hours == 48


@pytest.mark.django_db
def test_sla_policy_no_limits(data_fixture):
    """SLAPolicy created with no limits has both as None (fully optional)."""
    pipe = _create_pipe(data_fixture)

    policy = SLAPolicy.objects.create(pipe=pipe)

    policy.refresh_from_db()
    assert policy.phase_limit_hours is None
    assert policy.pipe_limit_hours is None


@pytest.mark.django_db
def test_sla_policy_one_to_one(data_fixture):
    """Creating two SLAPolicies for the same Pipe raises IntegrityError."""
    pipe = _create_pipe(data_fixture)

    SLAPolicy.objects.create(pipe=pipe, phase_limit_hours=8)

    with pytest.raises(IntegrityError):
        SLAPolicy.objects.create(pipe=pipe, pipe_limit_hours=24)


@pytest.mark.django_db
def test_card_sla_fields_defaults(data_fixture):
    """Card model has all four SLA fields with correct defaults."""
    user = data_fixture.create_user()
    workspace = data_fixture.create_workspace(user=user)
    pipe = Pipe.objects.create(workspace=workspace, name="Test Pipe", order=1)
    phase = _create_phase(pipe)

    card = _create_card(pipe, phase, user)

    card.refresh_from_db()
    assert card.sla_status == "on_time"
    assert card.sla_phase_deadline is None
    assert card.sla_pipe_deadline is None
    assert card.sla_phase_entered_at is None
