import logging

from django.db import transaction
from django.db.models import Q

from baserow.contrib.pipe.automation.services.models import (
    PipeCardEntersPhaseTriggerService,
    PipeCardLeavesPhaseTriggerService,
    SLAExpiredTriggerService,
    SLALateTriggerService,
)
from baserow.core.services.registries import (
    DispatchTypes,
    ServiceType,
    TriggerServiceTypeMixin,
)

logger = logging.getLogger(__name__)

PIPE_AUTOMATION_MAX_RECURSION_DEPTH = 3


def build_card_context_payload(card, from_phase, to_phase, event_type, dispatch_depth=0):
    """
    Build a rich context dict for card phase transition events.

    :param card: The Card instance that changed phase.
    :param from_phase: The Phase instance the card left (can be None).
    :param to_phase: The Phase instance the card entered (can be None).
    :param event_type: "card_enters_phase" or "card_leaves_phase".
    :param dispatch_depth: Current recursion depth (incremented before passing downstream).
    :return: Dict with card, phase, pipe and dispatch metadata.
    """
    payload = {
        "card": {
            "id": card.id,
            "card_number": card.card_number,
            "data": card.data,
            "created_by_id": card.created_by_id,
        },
        "current_phase": {
            "id": card.current_phase_id,
            "name": card.current_phase.name if hasattr(card, "current_phase") and card.current_phase else None,
        },
        "pipe": {
            "id": card.pipe_id,
            "name": card.pipe.name if hasattr(card, "pipe") and card.pipe else None,
        },
        "event_type": event_type,
        "_dispatch_depth": dispatch_depth,
    }

    if from_phase is not None:
        payload["from_phase"] = {
            "id": from_phase.id,
            "name": from_phase.name,
        }
    else:
        payload["from_phase"] = None

    if to_phase is not None:
        payload["to_phase"] = {
            "id": to_phase.id,
            "name": to_phase.name,
        }
    else:
        payload["to_phase"] = None

    return payload


class PipeCardEntersPhaseTriggerServiceType(TriggerServiceTypeMixin, ServiceType):
    """Service type that fires when a card enters a phase."""

    type = "pipe_card_enters_phase"
    model_class = PipeCardEntersPhaseTriggerService
    dispatch_types = [DispatchTypes.EVENT]

    def start_listening(self, on_event):
        super().start_listening(on_event)
        # Import inside method to avoid circular imports
        from baserow.contrib.pipe.signals import card_phase_changed

        card_phase_changed.connect(self._signal_receiver)

    def stop_listening(self):
        from baserow.contrib.pipe.signals import card_phase_changed

        card_phase_changed.disconnect(self._signal_receiver)

    def _signal_receiver(self, sender, card, from_phase, to_phase, user, **kwargs):
        dispatch_depth = kwargs.get("_dispatch_depth", 0)
        transaction.on_commit(lambda: self._handle_signal(card, from_phase, to_phase, dispatch_depth))

    def _handle_signal(self, card, from_phase, to_phase, dispatch_depth=0):
        current_depth = dispatch_depth
        if current_depth >= PIPE_AUTOMATION_MAX_RECURSION_DEPTH:
            logger.warning(
                f"Pipe automation recursion depth cap ({PIPE_AUTOMATION_MAX_RECURSION_DEPTH}) "
                f"hit for card {card.id}"
            )
            return

        payload = build_card_context_payload(
            card,
            from_phase,
            to_phase,
            event_type="card_enters_phase",
            dispatch_depth=current_depth + 1,
        )

        services = self.model_class.objects.filter(pipe=card.pipe).filter(
            Q(phase__isnull=True) | Q(phase=to_phase)
        )

        self.on_event(services, payload)


class PipeCardLeavesPhaseTriggerServiceType(TriggerServiceTypeMixin, ServiceType):
    """Service type that fires when a card leaves a phase."""

    type = "pipe_card_leaves_phase"
    model_class = PipeCardLeavesPhaseTriggerService
    dispatch_types = [DispatchTypes.EVENT]

    def start_listening(self, on_event):
        super().start_listening(on_event)
        from baserow.contrib.pipe.signals import card_phase_changed

        card_phase_changed.connect(self._signal_receiver)

    def stop_listening(self):
        from baserow.contrib.pipe.signals import card_phase_changed

        card_phase_changed.disconnect(self._signal_receiver)

    def _signal_receiver(self, sender, card, from_phase, to_phase, user, **kwargs):
        dispatch_depth = kwargs.get("_dispatch_depth", 0)
        transaction.on_commit(lambda: self._handle_signal(card, from_phase, to_phase, dispatch_depth))

    def _handle_signal(self, card, from_phase, to_phase, dispatch_depth=0):
        current_depth = dispatch_depth
        if current_depth >= PIPE_AUTOMATION_MAX_RECURSION_DEPTH:
            logger.warning(
                f"Pipe automation recursion depth cap ({PIPE_AUTOMATION_MAX_RECURSION_DEPTH}) "
                f"hit for card {card.id}"
            )
            return

        payload = build_card_context_payload(
            card,
            from_phase,
            to_phase,
            event_type="card_leaves_phase",
            dispatch_depth=current_depth + 1,
        )

        services = self.model_class.objects.filter(pipe=card.pipe).filter(
            Q(phase__isnull=True) | Q(phase=from_phase)
        )

        self.on_event(services, payload)


def build_sla_payload(card, sla_type, deadline, breach_time, time_exceeded):
    """
    Build a context dict for SLA breach events.

    :param card: The Card instance that breached SLA.
    :param sla_type: "late" or "expired".
    :param deadline: datetime of the SLA deadline.
    :param breach_time: datetime when the breach was detected.
    :param time_exceeded: timedelta of how much time over the deadline.
    :return: Dict with card/phase/pipe context plus SLA timing data.
    """
    payload = build_card_context_payload(
        card,
        from_phase=None,
        to_phase=card.current_phase if hasattr(card, "current_phase") else None,
        event_type="card_late" if sla_type == "late" else "card_expired",
    )
    # Format time_exceeded as human-readable string (e.g., "2h 30m")
    total_seconds = int(time_exceeded.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes = remainder // 60
    if hours > 0:
        time_exceeded_str = f"{hours}h {minutes}m"
    else:
        time_exceeded_str = f"{minutes}m"

    payload["sla"] = {
        "type": sla_type,
        "deadline": deadline.isoformat() if deadline else None,
        "breach_time": breach_time.isoformat() if breach_time else None,
        "time_exceeded": time_exceeded_str,
    }
    return payload


class SLALateTriggerServiceType(TriggerServiceTypeMixin, ServiceType):
    """Service type that fires when a card's phase SLA is breached (late)."""

    type = "sla_card_late"
    model_class = SLALateTriggerService
    dispatch_types = [DispatchTypes.EVENT]

    def start_listening(self, on_event):
        # No signal to connect — SLA triggers dispatched programmatically from Celery task.
        super().start_listening(on_event)

    def dispatch_sla_event(self, card, pipe, deadline, breach_time, time_exceeded):
        """
        Programmatically dispatch SLA late event for the given card/pipe.
        Called from dispatch_pipe_sla_automations Celery task.
        """
        payload = build_sla_payload(card, "late", deadline, breach_time, time_exceeded)
        services = self.model_class.objects.filter(pipe=pipe)
        self.on_event(services, payload)


class SLAExpiredTriggerServiceType(TriggerServiceTypeMixin, ServiceType):
    """Service type that fires when a card's pipe SLA is breached (expired)."""

    type = "sla_card_expired"
    model_class = SLAExpiredTriggerService
    dispatch_types = [DispatchTypes.EVENT]

    def start_listening(self, on_event):
        # No signal to connect — SLA triggers dispatched programmatically from Celery task.
        super().start_listening(on_event)

    def dispatch_sla_event(self, card, pipe, deadline, breach_time, time_exceeded):
        """
        Programmatically dispatch SLA expired event for the given card/pipe.
        Called from dispatch_pipe_sla_automations Celery task.
        """
        payload = build_sla_payload(card, "expired", deadline, breach_time, time_exceeded)
        services = self.model_class.objects.filter(pipe=pipe)
        self.on_event(services, payload)
