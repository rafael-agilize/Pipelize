from django.db import transaction

from baserow.contrib.pipe.exceptions import PhaseNotEmptyError, PhaseNotFoundError
from baserow.contrib.pipe.models import Phase, Pipe
from baserow.contrib.pipe.signals import (
    phase_created,
    phase_deleted,
    phase_updated,
    phases_reordered,
)


class PhaseHandler:
    @classmethod
    def get_phase(cls, phase_id: int) -> Phase:
        """
        Returns a phase by its ID.

        :param phase_id: The ID of the phase to retrieve.
        :raises PhaseNotFoundError: When no phase with the given ID exists.
        :return: The Phase instance.
        """

        try:
            return Phase.objects.select_related("pipe").get(pk=phase_id)
        except Phase.DoesNotExist:
            raise PhaseNotFoundError(
                f"Phase with id {phase_id} does not exist."
            )

    @classmethod
    def create_phase(cls, user, pipe: Pipe, name: str) -> Phase:
        """
        Creates a new phase in the given pipe.

        :param user: The user performing the operation.
        :param pipe: The pipe to create the phase in.
        :param name: The name of the new phase.
        :return: The created Phase instance.
        """

        with transaction.atomic():
            last_order = Phase.get_highest_order_of_queryset(
                Phase.objects.filter(pipe=pipe)
            )
            phase = Phase.objects.create(
                pipe=pipe,
                name=name,
                order=last_order + 1,
            )
            phase_created.send(PhaseHandler, phase=phase, user=user)

        return phase

    @classmethod
    def create_default_phases(cls, user, pipe: Pipe) -> list:
        """
        Creates the three default phases for a new pipe: To Do, In Progress, Done.

        :param user: The user performing the operation.
        :param pipe: The pipe to create default phases for.
        :return: List of created Phase instances.
        """

        default_phase_configs = [
            {"name": "To Do", "order": 1, "is_done_phase": False},
            {"name": "In Progress", "order": 2, "is_done_phase": False},
            {"name": "Done", "order": 3, "is_done_phase": True},
        ]

        created_phases = []
        with transaction.atomic():
            for config in default_phase_configs:
                phase = Phase.objects.create(
                    pipe=pipe,
                    name=config["name"],
                    order=config["order"],
                    is_done_phase=config["is_done_phase"],
                )
                phase_created.send(PhaseHandler, phase=phase, user=user)
                created_phases.append(phase)

        return created_phases

    @classmethod
    def update_phase(
        cls,
        user,
        phase: Phase,
        name: str = None,
        is_done_phase: bool = None,
        field_visibility: dict = None,
    ) -> Phase:
        """
        Updates the given phase. Only provided (non-None) fields are updated.

        If is_done_phase is set to True, any previously marked done phase in the same
        pipe will be unset to ensure only one done phase exists per pipe.

        :param user: The user performing the operation.
        :param phase: The Phase instance to update.
        :param name: The new name for the phase (optional).
        :param is_done_phase: Whether this phase is the done phase (optional).
        :param field_visibility: Field visibility config dict (optional).
        :return: The updated Phase instance.
        """

        with transaction.atomic():
            update_fields = []

            if name is not None:
                phase.name = name
                update_fields.append("name")

            if is_done_phase is not None:
                if is_done_phase:
                    # Unset any existing done phase in this pipe
                    Phase.objects.filter(
                        pipe=phase.pipe, is_done_phase=True
                    ).exclude(pk=phase.pk).update(is_done_phase=False)
                phase.is_done_phase = is_done_phase
                update_fields.append("is_done_phase")

            if field_visibility is not None:
                phase.field_visibility = field_visibility
                update_fields.append("field_visibility")

            if update_fields:
                update_fields.append("updated_on")
                phase.save(update_fields=update_fields)

            phase_updated.send(PhaseHandler, phase=phase, user=user)

        return phase

    @classmethod
    def delete_phase(cls, user, phase: Phase) -> None:
        """
        Deletes the given phase. Raises PhaseNotEmptyError if the phase still
        contains non-trashed cards.

        :param user: The user performing the operation.
        :param phase: The Phase instance to delete.
        :raises PhaseNotEmptyError: When the phase still contains cards.
        """

        # Guard against Card model not yet existing (plan 02-02).
        # Once Card model is available this check will naturally work.
        try:
            from baserow.contrib.pipe.models import Card

            if Card.objects.filter(
                current_phase=phase, trashed=False
            ).exists():
                raise PhaseNotEmptyError(
                    f"Phase '{phase.name}' cannot be deleted because it still "
                    f"contains cards. Move or delete all cards first."
                )
        except ImportError:
            # Card model not yet available — skip the check
            pass

        with transaction.atomic():
            phase_id = phase.pk
            pipe = phase.pipe
            phase.delete()
            phase_deleted.send(
                PhaseHandler, phase_id=phase_id, pipe=pipe, user=user
            )

    @classmethod
    def reorder_phases(cls, user, pipe: Pipe, new_order: list) -> list:
        """
        Reorders the phases in the given pipe according to new_order (list of PKs).

        :param user: The user performing the operation.
        :param pipe: The pipe whose phases are being reordered.
        :param new_order: A list of phase IDs in the desired order.
        :return: The full ordered list of phase IDs.
        """

        with transaction.atomic():
            full_order = Phase.order_objects(
                Phase.objects.filter(pipe=pipe), new_order
            )
            phases_reordered.send(
                PhaseHandler, pipe=pipe, user=user, order=full_order
            )

        return full_order
