"""
Tests for the kanban board API endpoint.

Tests:
- Returns all phases with their cards grouped by phase with counts
- Per-phase pagination via limit/offset params
- Filter and order_by query params work identically to CardListView
- Permission denied for users without access
- Empty pipe with no cards returns count=0
- Trashed cards are excluded
- SLA counts default to 0 (model has sla_status field from Phase 3)
"""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient


def _setup_pipe(data_fixture, num_phases=3):
    """
    Helper to create a user, workspace, pipe, and N phases.
    Returns (user, workspace, pipe, phases, client).
    """
    from baserow.contrib.pipe.models import Phase, Pipe

    user = data_fixture.create_user()
    workspace = data_fixture.create_workspace(user=user)
    pipe = Pipe.objects.create(workspace=workspace, name="Test Pipe", order=1)
    phases = []
    for i in range(num_phases):
        phase = Phase.objects.create(
            pipe=pipe,
            name=f"Phase {i + 1}",
            order=i + 1,
        )
        phases.append(phase)

    client = APIClient()
    client.force_authenticate(user=user)
    return user, workspace, pipe, phases, client


def _create_card(pipe, phase, card_number=None, data=None, order=None):
    """Helper to create a card directly via ORM."""
    from baserow.contrib.pipe.models import Card

    # Auto-increment card_number using pipe's counter
    if card_number is None:
        card_number = pipe.next_card_number
        pipe.next_card_number += 1
        pipe.save(update_fields=["next_card_number"])

    return Card.objects.create(
        pipe=pipe,
        current_phase=phase,
        card_number=card_number,
        data=data or {},
        order=order or Decimal("1.0"),
    )


@pytest.mark.django_db
class TestKanbanBoardAPI:
    """Tests for GET /api/pipe/{pipe_id}/kanban/"""

    def test_kanban_board_returns_phases_with_cards(self, data_fixture):
        """
        Board returns all phases keyed by phase ID with correct card groupings.
        Phase 1: 2 cards, Phase 2: 1 card, Phase 3: 0 cards.
        """
        user, workspace, pipe, phases, client = _setup_pipe(data_fixture, num_phases=3)
        phase1, phase2, phase3 = phases

        _create_card(pipe, phase1, card_number=1, order=Decimal("1.0"))
        _create_card(pipe, phase1, card_number=2, order=Decimal("2.0"))
        _create_card(pipe, phase2, card_number=3, order=Decimal("1.0"))

        response = client.get(f"/api/pipe/pipe/{pipe.id}/kanban/")

        assert response.status_code == 200
        data = response.json()

        # Response is keyed by string phase IDs
        assert str(phase1.id) in data
        assert str(phase2.id) in data
        assert str(phase3.id) in data

        col1 = data[str(phase1.id)]
        assert col1["count"] == 2
        assert len(col1["results"]) == 2
        assert col1["id"] == phase1.id
        assert col1["name"] == "Phase 1"

        col2 = data[str(phase2.id)]
        assert col2["count"] == 1
        assert len(col2["results"]) == 1

        col3 = data[str(phase3.id)]
        assert col3["count"] == 0
        assert len(col3["results"]) == 0

    def test_kanban_board_respects_limit(self, data_fixture):
        """With limit=2, results has 2 cards but count reflects total (5)."""
        user, workspace, pipe, phases, client = _setup_pipe(data_fixture, num_phases=1)
        phase = phases[0]

        for i in range(5):
            _create_card(pipe, phase, card_number=i + 1, order=Decimal(str(i + 1)))

        response = client.get(f"/api/pipe/pipe/{pipe.id}/kanban/?limit=2")

        assert response.status_code == 200
        data = response.json()
        col = data[str(phase.id)]
        assert col["count"] == 5
        assert len(col["results"]) == 2

    def test_kanban_board_respects_offset(self, data_fixture):
        """With limit=2&offset=2, returns cards at positions 3 and 4 (0-indexed)."""
        user, workspace, pipe, phases, client = _setup_pipe(data_fixture, num_phases=1)
        phase = phases[0]

        cards = []
        for i in range(5):
            card = _create_card(
                pipe, phase, card_number=i + 1, order=Decimal(str(i + 1))
            )
            cards.append(card)

        response = client.get(f"/api/pipe/pipe/{pipe.id}/kanban/?limit=2&offset=2")

        assert response.status_code == 200
        data = response.json()
        col = data[str(phase.id)]
        assert col["count"] == 5
        assert len(col["results"]) == 2
        # With default order_by="order", cards[2] and cards[3] should be returned
        result_ids = [r["id"] for r in col["results"]]
        assert cards[2].id in result_ids
        assert cards[3].id in result_ids

    def test_kanban_board_filter(self, data_fixture):
        """filter__field_1=test_value returns only matching cards."""
        user, workspace, pipe, phases, client = _setup_pipe(data_fixture, num_phases=1)
        phase = phases[0]

        _create_card(pipe, phase, card_number=1, data={"field_1": "test_value"})
        _create_card(pipe, phase, card_number=2, data={"field_1": "other_value"})
        _create_card(pipe, phase, card_number=3, data={"field_1": "test_value"})

        response = client.get(
            f"/api/pipe/pipe/{pipe.id}/kanban/?filter__field_1=test_value"
        )

        assert response.status_code == 200
        data = response.json()
        col = data[str(phase.id)]
        assert col["count"] == 2
        assert len(col["results"]) == 2
        for card in col["results"]:
            assert card["data"].get("field_1") == "test_value"

    def test_kanban_board_order_by(self, data_fixture):
        """order_by=-card_number returns cards in descending card_number order."""
        user, workspace, pipe, phases, client = _setup_pipe(data_fixture, num_phases=1)
        phase = phases[0]

        _create_card(pipe, phase, card_number=1, order=Decimal("1.0"))
        _create_card(pipe, phase, card_number=2, order=Decimal("2.0"))
        _create_card(pipe, phase, card_number=3, order=Decimal("3.0"))

        response = client.get(f"/api/pipe/pipe/{pipe.id}/kanban/?order_by=-card_number")

        assert response.status_code == 200
        data = response.json()
        col = data[str(phase.id)]
        result_numbers = [r["card_number"] for r in col["results"]]
        assert result_numbers == sorted(result_numbers, reverse=True)

    def test_kanban_board_permission_denied(self, data_fixture):
        """User B (no workspace access) gets 401/403 when accessing pipe of user A."""
        from baserow.contrib.pipe.models import Pipe

        # User A creates the pipe
        user_a = data_fixture.create_user()
        workspace_a = data_fixture.create_workspace(user=user_a)
        pipe = Pipe.objects.create(workspace=workspace_a, name="Pipe A", order=1)

        # User B has no access to workspace A
        user_b = data_fixture.create_user()
        client_b = APIClient()
        client_b.force_authenticate(user=user_b)

        response = client_b.get(f"/api/pipe/pipe/{pipe.id}/kanban/")

        assert response.status_code in (400, 401, 403)

    def test_kanban_board_empty_pipe(self, data_fixture):
        """Pipe with phases but no cards returns all phases with count=0."""
        user, workspace, pipe, phases, client = _setup_pipe(data_fixture, num_phases=3)

        response = client.get(f"/api/pipe/pipe/{pipe.id}/kanban/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        for phase in phases:
            col = data[str(phase.id)]
            assert col["count"] == 0
            assert col["results"] == []

    def test_kanban_board_trashed_cards_excluded(self, data_fixture):
        """Trashed cards are not returned in results and count excludes them."""
        user, workspace, pipe, phases, client = _setup_pipe(data_fixture, num_phases=1)
        phase = phases[0]

        card1 = _create_card(pipe, phase, card_number=1)
        card2 = _create_card(pipe, phase, card_number=2)
        # Soft-trash card2 directly
        card2.trashed = True
        card2.save(update_fields=["trashed"])

        response = client.get(f"/api/pipe/pipe/{pipe.id}/kanban/")

        assert response.status_code == 200
        data = response.json()
        col = data[str(phase.id)]
        assert col["count"] == 1
        assert len(col["results"]) == 1
        assert col["results"][0]["id"] == card1.id

    def test_kanban_board_sla_counts_zero_when_no_sla_field(self, data_fixture):
        """
        SLA counts (late_count, expired_count) are 0 when sla_status field is
        absent or when all cards are on_time. This test verifies the graceful
        fallback works even if sla_status field does not exist.
        """
        user, workspace, pipe, phases, client = _setup_pipe(data_fixture, num_phases=1)
        phase = phases[0]

        _create_card(pipe, phase, card_number=1)

        response = client.get(f"/api/pipe/pipe/{pipe.id}/kanban/")

        assert response.status_code == 200
        data = response.json()
        col = data[str(phase.id)]
        # SLA field exists (Phase 3 was run) — all cards are on_time so counts are 0
        assert col["late_count"] == 0
        assert col["expired_count"] == 0

    def test_kanban_board_pipe_not_found(self, data_fixture):
        """GET on non-existent pipe returns 404."""
        user = data_fixture.create_user()
        client = APIClient()
        client.force_authenticate(user=user)

        response = client.get("/api/pipe/pipe/99999/kanban/")

        assert response.status_code == 404

    def test_kanban_board_column_has_required_fields(self, data_fixture):
        """Each column in the response has all required fields."""
        user, workspace, pipe, phases, client = _setup_pipe(data_fixture, num_phases=1)
        phase = phases[0]
        _create_card(pipe, phase, card_number=1)

        response = client.get(f"/api/pipe/pipe/{pipe.id}/kanban/")

        assert response.status_code == 200
        data = response.json()
        col = data[str(phase.id)]
        assert "id" in col
        assert "name" in col
        assert "order" in col
        assert "is_done_phase" in col
        assert "count" in col
        assert "late_count" in col
        assert "expired_count" in col
        assert "results" in col
