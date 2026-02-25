from decimal import Decimal

from django.db import transaction

from baserow.contrib.pipe.exceptions import CardAlreadyInPhaseError
from baserow.contrib.pipe.models import Card, CardPhaseHistory, Phase
from baserow.contrib.pipe.signals import card_phase_changed


class CardService:
    @classmethod
    def transition_card(cls, user, card_id: int, to_phase: Phase) -> Card:
        """
        Moves a card to a different phase. Uses select_for_update(of=("self",)) on the
        Card row to prevent race conditions when two concurrent transition requests
        arrive for the same card.

        The card appears at the top of the destination phase (order=Decimal("0.5")).

        :param user: The user performing the transition.
        :param card_id: The ID of the card to transition.
        :param to_phase: The destination Phase instance.
        :raises CardAlreadyInPhaseError: When the card is already in to_phase.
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

            card.current_phase = to_phase
            card.order = Decimal("0.5")  # Appears at top of destination phase
            card.save(update_fields=["current_phase", "order", "updated_on"])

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
            )

        return card
