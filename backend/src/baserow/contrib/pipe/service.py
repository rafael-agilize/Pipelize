from decimal import Decimal

from django.db import transaction

from baserow.contrib.pipe.exceptions import CardAlreadyInPhaseError
from baserow.contrib.pipe.handler import PhaseRuleHandler
from baserow.contrib.pipe.models import Card, CardPhaseHistory, Phase
from baserow.contrib.pipe.signals import card_phase_changed


class CardService:
    @classmethod
    def _get_intermediate_phases(cls, from_phase: Phase, to_phase: Phase) -> list:
        """
        Returns all phases strictly between from_phase and to_phase (exclusive)
        ordered by ascending order value. Used for skip-phase enforcement on
        forward moves.

        For backward moves (from_phase.order >= to_phase.order), returns an empty
        list — backward transitions do not validate intermediate phase exit rules.

        :param from_phase: The phase the card is exiting.
        :param to_phase: The destination phase.
        :return: List of Phase instances between from_phase and to_phase.
        """

        if from_phase.order >= to_phase.order:
            return []
        return list(
            Phase.objects.filter(
                pipe=from_phase.pipe,
                order__gt=from_phase.order,
                order__lt=to_phase.order,
            ).order_by("order")
        )

    @classmethod
    def transition_card(cls, user, card_id: int, to_phase: Phase, _dispatch_depth=0) -> Card:
        """
        Moves a card to a different phase. Uses select_for_update(of=("self",)) on the
        Card row to prevent race conditions when two concurrent transition requests
        arrive for the same card.

        Phase exit rules are validated inside the locked transaction — after the row
        lock is acquired but before card.save(). This prevents a race condition where
        field data changes between validation and save (Pitfall 1 from research).

        For forward moves, intermediate phases' exit rules are also validated
        (skip-phase enforcement: cards must pass through each phase's rules).

        The card appears at the top of the destination phase (order=Decimal("0.5")).

        :param user: The user performing the transition.
        :param card_id: The ID of the card to transition.
        :param to_phase: The destination Phase instance.
        :raises CardAlreadyInPhaseError: When the card is already in to_phase.
        :raises PhaseRuleViolationError: When required field rules are not satisfied.
        :return: The updated Card instance.
        """

        with transaction.atomic():
            # Lock the Card row to serialise concurrent transition requests
            card = Card.objects.select_for_update(of=("self",)).get(pk=card_id)
            from_phase = card.current_phase

            if from_phase.pk == to_phase.pk:
                raise CardAlreadyInPhaseError(
                    f"Card #{card.card_number} is already in phase '{to_phase.name}'."
                )

            # Compute direction (True = moving to a higher-order phase)
            is_forward = to_phase.order > from_phase.order

            # Skip-phase enforcement: validate exit rules for all intermediate phases
            # on forward moves before validating the source phase itself.
            intermediate_phases = cls._get_intermediate_phases(from_phase, to_phase)
            for phase in intermediate_phases:
                PhaseRuleHandler.validate_exit_rules(card, phase, to_phase, is_forward)

            # Validate exit rules on the source phase (inside the lock — critical)
            PhaseRuleHandler.validate_exit_rules(card, from_phase, to_phase, is_forward)

            card.current_phase = to_phase
            card.order = Decimal("0.5")  # Appears at top of destination phase
            card.save(update_fields=["current_phase", "order", "updated_on"])

            # Wire SLA: freeze, reinitialize, or reset based on phase type.
            # MUST execute before reset_pipe_automation_config_on_transition to
            # avoid stale SLA status when automation config is cleared (Pitfall 3).
            # Local import to avoid circular imports (Pitfall 1).
            from baserow.contrib.pipe.services.sla import SLAHandler
            if to_phase.is_done_phase:
                SLAHandler.freeze_sla(card)
            elif from_phase.is_done_phase:
                # Reopening from terminal phase — reinitialize full SLA
                SLAHandler.initialize_deadlines(card)
            else:
                SLAHandler.reset_phase_deadline(card)

            # Reset SLA automation late_fired flag so the trigger can fire again
            # in the new phase (Pitfall 6 prevention from 05-RESEARCH.md).
            # expired_fired is NOT reset — pipe-level SLA is cumulative.
            from baserow.contrib.pipe.automation.tasks import (
                reset_pipe_automation_config_on_transition,
            )

            reset_pipe_automation_config_on_transition(card.id, card.pipe)

            CardPhaseHistory.objects.create(
                card=card,
                user_id=user.pk,
                user_name=user.first_name,
                event_type="phase_changed",
                metadata={
                    "from_phase_id": from_phase.pk,
                    "from_phase_name": from_phase.name,
                    "to_phase_id": to_phase.pk,
                    "to_phase_name": to_phase.name,
                },
            )
            card_phase_changed.send(
                CardService,
                card=card,
                user=user,
                from_phase=from_phase,
                to_phase=to_phase,
                _dispatch_depth=_dispatch_depth,
            )

        return card
