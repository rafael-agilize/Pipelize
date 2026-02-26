from decimal import Decimal
from typing import TYPE_CHECKING

from django.db import transaction

if TYPE_CHECKING:
    from django.db.models import QuerySet

from baserow.contrib.pipe.exceptions import (
    CardNotFoundError,
    CommentNotFoundError,
    NestedReplyNotAllowedError,
    NoPhaseAvailableError,
    PhaseNotEmptyError,
    PhaseNotFoundError,
    PhaseRuleNotFoundError,
    PhaseRuleViolationError,
    PipeFieldNotFoundError,
    StartFormDisabledError,
    StartFormNotFoundError,
)
from baserow.contrib.pipe.models import Card, CardComment, CardPhaseHistory, Phase, PhaseRule, Pipe, PipeField, StartForm
from baserow.contrib.pipe.signals import (
    card_created,
    card_deleted,
    card_updated,
    comment_created,
    phase_created,
    phase_deleted,
    phase_rule_created,
    phase_rule_deleted,
    phase_rule_updated,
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
            return Phase.objects.select_related("pipe", "pipe__workspace").get(pk=phase_id)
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

            # Auto-create a disabled StartForm so admins can configure it immediately.
            StartForm.objects.create(pipe=pipe)

            # Seed default "Title" field so new cards have at least one field
            PipeField.objects.create(
                pipe=pipe,
                name="Title",
                field_type="text",
                order=1,
                required=True,
            )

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


class CardHandler:
    @classmethod
    def get_card(cls, card_id: int) -> Card:
        """
        Returns a card by its ID (excluding trashed cards).

        :param card_id: The ID of the card to retrieve.
        :raises CardNotFoundError: When no non-trashed card with the given ID exists.
        :return: The Card instance with pipe and current_phase pre-fetched.
        """

        try:
            return Card.objects.select_related(
                "pipe", "pipe__workspace", "current_phase"
            ).get(pk=card_id, trashed=False)
        except Card.DoesNotExist:
            raise CardNotFoundError(f"Card with id {card_id} does not exist.")

    @classmethod
    def list_cards(cls, phase: Phase, order_by: str = "order") -> "QuerySet":
        """
        Returns all non-trashed cards in a phase, ordered as specified.

        :param phase: The phase to list cards for.
        :param order_by: The field to order by (default: "order").
        :return: A queryset of Card instances.
        """

        return Card.objects.filter(current_phase=phase, trashed=False).order_by(
            order_by
        )

    @classmethod
    def create_card(cls, user, pipe: Pipe, phase: Phase, data: dict = None) -> Card:
        """
        Creates a new card in the given phase, assigning a unique sequential card
        number by locking the Pipe row with select_for_update to prevent race conditions.

        The card appears at the top of the phase with order=Decimal("0.5").

        :param user: The user creating the card.
        :param pipe: The pipe to create the card in.
        :param phase: The phase to place the new card in.
        :param data: Optional dict of initial field values {str(field_id): value}.
        :return: The created Card instance.
        """

        if data is None:
            data = {}

        with transaction.atomic():
            # Lock the Pipe row to serialise card number assignment — prevents
            # two concurrent creates from getting the same card_number.
            locked_pipe = Pipe.objects.select_for_update(of=("self",)).get(pk=pipe.pk)
            card_number = locked_pipe.next_card_number
            locked_pipe.next_card_number = card_number + 1
            locked_pipe.save(update_fields=["next_card_number"])

            card = Card.objects.create(
                pipe=locked_pipe,
                current_phase=phase,
                created_by=user,
                card_number=card_number,
                data=data,
                order=Decimal("0.5"),
            )
            # Wire SLA: initialize deadlines immediately after card creation.
            # Local import to avoid circular imports (same pattern as service.py).
            from baserow.contrib.pipe.services.sla import SLAHandler
            SLAHandler.initialize_deadlines(card)
            CardPhaseHistory.objects.create(
                card=card,
                user_id=user.pk if user else None,
                user_name=user.first_name if user else "Guest",
                event_type="card_created",
                metadata={"phase_id": phase.pk, "phase_name": phase.name},
            )
            card_created.send(CardHandler, card=card, user=user)

        return card

    @classmethod
    def update_card(cls, user, card: Card, data: dict) -> Card:
        """
        Merges the provided field values into the card's data JSONField.
        Records an audit trail entry with the changed field IDs.

        :param user: The user performing the update.
        :param card: The Card instance to update.
        :param data: Dict of field values to merge {str(field_id): value}.
        :return: The updated Card instance.
        """

        with transaction.atomic():
            # Track which fields are changing for the audit trail
            changed_field_ids = list(data.keys())

            # Merge provided keys into the existing data
            card.data = {**card.data, **data}
            card.save(update_fields=["data", "updated_on"])

            CardPhaseHistory.objects.create(
                card=card,
                user_id=user.pk,
                user_name=user.first_name,
                event_type="field_edited",
                metadata={"changed_field_ids": changed_field_ids},
            )
            card_updated.send(
                CardHandler, card=card, user=user, updated_fields=changed_field_ids
            )

        return card

    @classmethod
    def delete_card(cls, user, card: Card) -> None:
        """
        Soft-deletes a card using Baserow's trash system so it can be restored later.
        Records an audit trail entry and sends the card_deleted signal.

        The card is trashed (not permanently deleted). It will disappear from the
        card list and can be restored from the workspace trash.

        :param user: The user performing the deletion.
        :param card: The Card instance to soft-delete.
        """

        from baserow.core.trash.handler import TrashHandler

        with transaction.atomic():
            # Fetch the workspace for the trash handler signature
            pipe = card.pipe
            workspace = pipe.workspace

            CardPhaseHistory.objects.create(
                card=card,
                user_id=user.pk,
                user_name=user.first_name,
                event_type="deleted",
                metadata={},
            )
            # Use Baserow's trash system — sets trashed=True and creates TrashEntry
            TrashHandler.trash(
                requesting_user=user,
                workspace=workspace,
                application=pipe,
                trash_item=card,
            )
            card_deleted.send(CardHandler, card=card, user=user)


class CardCommentHandler:
    @classmethod
    def create_comment(
        cls,
        user,
        card: Card,
        message: dict,
        parent: CardComment = None,
    ) -> CardComment:
        """
        Creates a new comment on a card with optional one-level threading.
        Enforces the rule that replies can only be made to top-level comments.

        :param user: The user creating the comment.
        :param card: The Card to comment on.
        :param message: Rich text JSONField dict (same format as RowComment.message).
        :param parent: Optional top-level CardComment to reply to. Must have parent=None.
        :raises NestedReplyNotAllowedError: When the parent comment is itself a reply.
        :return: The created CardComment instance.
        """

        if parent is not None and parent.parent_id is not None:
            raise NestedReplyNotAllowedError(
                "Replies to replies are not allowed. Only one level of threading is supported."
            )

        with transaction.atomic():
            comment = CardComment.objects.create(
                card=card,
                user=user,
                message=message,
                parent=parent,
            )
            CardPhaseHistory.objects.create(
                card=card,
                user_id=user.pk,
                user_name=user.first_name,
                event_type="comment_added",
                metadata={"comment_id": comment.pk},
            )
            comment_created.send(CardCommentHandler, comment=comment, card=card, user=user)

        return comment

    @classmethod
    def list_comments(cls, card: Card) -> "QuerySet":
        """
        Returns top-level non-trashed comments for a card with replies prefetched.

        :param card: The Card to list comments for.
        :return: A queryset of top-level CardComment instances.
        """

        return (
            CardComment.objects.filter(card=card, trashed=False, parent=None)
            .prefetch_related("replies")
            .select_related("user")
        )


class PhaseRuleHandler:
    @classmethod
    def get_active_rules_for_phase(cls, phase: Phase) -> list:
        """
        Returns all active rules for the given phase resolved to their concrete subtypes.

        :param phase: The Phase to get rules for.
        :return: List of concrete PhaseRule subtype instances.
        """

        from baserow.core.db import specific_iterator

        qs = PhaseRule.objects.filter(phase=phase, is_active=True).select_related(
            "content_type"
        )
        return list(specific_iterator(qs))

    @classmethod
    def validate_exit_rules(
        cls, card, phase: Phase, to_phase: Phase, is_forward: bool
    ) -> None:
        """
        Validates all active exit rules for the given phase.

        Raises PhaseRuleViolationError with a structured payload if any rules fail.
        Rules with direction="forward" are skipped for backward moves.
        Rules referencing hidden fields are skipped (visibility safety net).

        :param card: The Card instance being moved.
        :param phase: The Phase the card is exiting.
        :param to_phase: The Phase the card is moving to.
        :param is_forward: True if the card is moving forward (higher order), False for backward.
        :raises PhaseRuleViolationError: When one or more rules fail.
        """

        from baserow.contrib.pipe.models import RequiredFieldRule

        active_rules = cls.get_active_rules_for_phase(phase)
        if not active_rules:
            return

        visibility = phase.field_visibility or {}
        failed = []

        for rule in active_rules:
            rule_type = rule.get_type()

            # Skip forward-only rules when moving backward
            if (
                hasattr(rule, "direction")
                and rule.direction == RequiredFieldRule.DIRECTION_FORWARD
                and not is_forward
            ):
                continue

            # Skip rules referencing hidden fields (visibility safety net)
            if hasattr(rule, "field_id"):
                field_visible = visibility.get(str(rule.field_id), True)
                if not field_visible:
                    continue

            if not rule_type.validate_exit(card, rule):
                failed.append(rule_type.get_error_payload(card, rule))

        if failed:
            raise PhaseRuleViolationError(failed_rules=failed)

    @classmethod
    def validate_entry_rules(cls, card, to_phase: Phase) -> None:
        """
        Validates entry rules for the target phase. Currently a no-op reserved
        for future rule types.

        :param card: The Card instance being moved.
        :param to_phase: The Phase the card is entering.
        """

        pass  # Future extensibility

    @classmethod
    def get_rule(cls, rule_id: int) -> PhaseRule:
        """
        Returns a PhaseRule by its ID, resolved to its concrete subtype.

        :param rule_id: The ID of the rule to retrieve.
        :raises PhaseRuleNotFoundError: When no rule with the given ID exists.
        :return: The concrete PhaseRule subtype instance.
        """

        from baserow.core.db import specific_iterator

        try:
            qs = PhaseRule.objects.filter(pk=rule_id).select_related("content_type")
            results = list(specific_iterator(qs))
            if not results:
                raise PhaseRuleNotFoundError(
                    f"PhaseRule with id {rule_id} does not exist."
                )
            return results[0]
        except PhaseRule.DoesNotExist:
            raise PhaseRuleNotFoundError(
                f"PhaseRule with id {rule_id} does not exist."
            )

    @classmethod
    def create_rule(cls, user, phase: Phase, rule_type_name: str, data: dict) -> PhaseRule:
        """
        Creates a new phase rule of the given type.

        :param user: The user performing the operation.
        :param phase: The Phase to create the rule for.
        :param rule_type_name: The rule type identifier (e.g. "required_field").
        :param data: Dict of rule-specific field values.
        :return: The created concrete PhaseRule subtype instance.
        """

        from baserow.contrib.pipe.registries import phase_rule_type_registry

        rule_type = phase_rule_type_registry.get(rule_type_name)
        model_class = rule_type.model_class

        with transaction.atomic():
            create_kwargs = {"phase": phase}
            allowed = set(rule_type.allowed_fields) - {"type"}
            for field in allowed:
                if field in data:
                    create_kwargs[field] = data[field]
            rule = model_class.objects.create(**create_kwargs)
            phase_rule_created.send(PhaseRuleHandler, rule=rule, user=user)

        return rule

    @classmethod
    def update_rule(cls, user, rule: PhaseRule, data: dict) -> PhaseRule:
        """
        Updates a phase rule with the provided data.

        :param user: The user performing the operation.
        :param rule: The concrete PhaseRule instance to update.
        :param data: Dict of fields to update.
        :return: The updated PhaseRule instance.
        """

        rule_type = rule.get_type()
        allowed = set(rule_type.allowed_fields) - {"type"}

        with transaction.atomic():
            update_fields = []
            for field in allowed:
                if field in data:
                    setattr(rule, field, data[field])
                    update_fields.append(field)
            if update_fields:
                update_fields.append("updated_on")
                rule.save(update_fields=update_fields)
            phase_rule_updated.send(PhaseRuleHandler, rule=rule, user=user)

        return rule

    @classmethod
    def delete_rule(cls, user, rule: PhaseRule) -> None:
        """
        Deletes a phase rule.

        :param user: The user performing the operation.
        :param rule: The concrete PhaseRule instance to delete.
        """

        with transaction.atomic():
            rule_id = rule.pk
            rule.delete()
            phase_rule_deleted.send(
                PhaseRuleHandler, rule_id=rule_id, user=user
            )


class StartFormHandler:
    @classmethod
    def get_start_form(cls, pipe_id: int) -> "StartForm":
        """
        Get start form by pipe ID.

        :param pipe_id: The ID of the pipe whose start form to retrieve.
        :raises StartFormNotFoundError: When no start form exists for the given pipe.
        :return: The StartForm instance.
        """

        try:
            return StartForm.objects.select_related("pipe", "pipe__workspace").get(
                pipe_id=pipe_id
            )
        except StartForm.DoesNotExist:
            raise StartFormNotFoundError(
                f"Start form for pipe {pipe_id} not found."
            )

    @classmethod
    def get_public_form_by_token(cls, token: str) -> "StartForm":
        """
        Get start form by public token.

        :param token: The public token of the start form.
        :raises StartFormNotFoundError: When no start form with the given token exists.
        :raises StartFormDisabledError: When the start form is not public.
        :return: The StartForm instance.
        """

        try:
            form = StartForm.objects.select_related("pipe", "pipe__workspace").get(
                token=token
            )
        except StartForm.DoesNotExist:
            raise StartFormNotFoundError("Start form not found.")
        if not form.public:
            raise StartFormDisabledError(
                "This form is not currently accepting submissions."
            )
        return form

    @classmethod
    def update_start_form(cls, user, form: "StartForm", **kwargs) -> "StartForm":
        """
        Update start form configuration: title, description, field_options, public.

        :param user: The user performing the update.
        :param form: The StartForm instance to update.
        :param kwargs: Fields to update (title, description, field_options, public).
        :return: The updated StartForm instance.
        """

        for key in ("title", "description", "field_options", "public"):
            if key in kwargs:
                setattr(form, key, kwargs[key])
        form.save()
        return form

    @classmethod
    def get_first_phase(cls, pipe) -> "Phase":
        """
        Resolve the first phase of the pipe by order.

        :param pipe: The Pipe instance.
        :raises NoPhaseAvailableError: When the pipe has no phases configured.
        :return: The Phase instance with the lowest order.
        """

        first = Phase.objects.filter(pipe=pipe).order_by("order").first()
        if first is None:
            raise NoPhaseAvailableError("The pipe has no phases configured.")
        return first

    @classmethod
    def submit(cls, user, form: "StartForm", data: dict) -> "Card":
        """
        Submit form data to create a card in the first phase.

        Filters the submitted data to only include field_ids that are enabled
        in form.field_options. user can be None for guest submissions (plan 06-02).

        :param user: The user submitting the form (or None for guest).
        :param form: The StartForm instance.
        :param data: Dict of field values {str(field_id): value}.
        :return: The created Card instance.
        """

        # Only keep fields that are enabled in the form
        allowed_field_ids = {str(opt["field_id"]) for opt in form.field_options}
        filtered_data = {k: v for k, v in data.items() if k in allowed_field_ids}

        first_phase = cls.get_first_phase(form.pipe)
        card = CardHandler.create_card(user, form.pipe, first_phase, data=filtered_data)
        return card


class PipeFieldHandler:
    @classmethod
    def get_field(cls, field_id: int) -> PipeField:
        try:
            return PipeField.objects.select_related("pipe", "pipe__workspace").get(
                pk=field_id
            )
        except PipeField.DoesNotExist:
            raise PipeFieldNotFoundError(
                f"PipeField with id {field_id} does not exist."
            )

    @classmethod
    def list_fields(cls, pipe: Pipe) -> "QuerySet":
        return PipeField.objects.filter(pipe=pipe).order_by("order")

    @classmethod
    def create_field(
        cls, pipe: Pipe, name: str, field_type: str, required: bool = False, options: dict = None
    ) -> PipeField:
        if options is None:
            options = {}
        with transaction.atomic():
            last_order = PipeField.get_highest_order_of_queryset(
                PipeField.objects.filter(pipe=pipe)
            )
            field = PipeField.objects.create(
                pipe=pipe,
                name=name,
                field_type=field_type,
                order=last_order + 1,
                required=required,
                options=options,
            )
        return field

    @classmethod
    def update_field(cls, field: PipeField, **kwargs) -> PipeField:
        update_fields = []
        for key in ("name", "field_type", "required", "options"):
            if key in kwargs:
                setattr(field, key, kwargs[key])
                update_fields.append(key)
        if update_fields:
            update_fields.append("updated_on")
            field.save(update_fields=update_fields)
        return field

    @classmethod
    def delete_field(cls, field: PipeField) -> None:
        field.delete()

    @classmethod
    def reorder_fields(cls, pipe: Pipe, new_order: list) -> list:
        with transaction.atomic():
            return PipeField.order_objects(
                PipeField.objects.filter(pipe=pipe), new_order
            )
