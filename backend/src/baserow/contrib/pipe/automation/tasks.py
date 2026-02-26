import logging

from django.db import transaction

from baserow.core.services.registries import service_type_registry

logger = logging.getLogger(__name__)


def dispatch_pipe_sla_automations(card, pipe, sla_status, deadline, breach_time, time_exceeded):
    """
    Called by the Phase 3 SLA Celery task when a card breaches SLA.
    Uses PipeAutomationConfig for atomic once-only firing.

    Args:
        card: Card instance
        pipe: Pipe instance
        sla_status: "late" or "expired"
        deadline: datetime of the SLA deadline
        breach_time: datetime when the breach was detected
        time_exceeded: timedelta of how much time over the deadline
    """
    from baserow.contrib.pipe.automation.models import PipeAutomationConfig

    with transaction.atomic():
        config, _ = PipeAutomationConfig.objects.select_for_update().get_or_create(
            card_id=card.id, pipe=pipe
        )

        if sla_status == "late":
            if config.late_fired:
                return  # Already fired for this breach
            service_type = service_type_registry.get("sla_card_late")
            service_type.dispatch_sla_event(card, pipe, deadline, breach_time, time_exceeded)
            config.late_fired = True
            config.save(update_fields=["late_fired"])

        elif sla_status == "expired":
            if config.expired_fired:
                return  # Already fired for this breach
            # If late hasn't fired yet, fire it first (card skipped late, went to expired)
            if not config.late_fired:
                late_service_type = service_type_registry.get("sla_card_late")
                late_service_type.dispatch_sla_event(card, pipe, deadline, breach_time, time_exceeded)
                config.late_fired = True

            service_type = service_type_registry.get("sla_card_expired")
            service_type.dispatch_sla_event(card, pipe, deadline, breach_time, time_exceeded)
            config.expired_fired = True
            config.save(update_fields=["late_fired", "expired_fired"])


def reset_pipe_automation_config_on_transition(card_id, pipe):
    """
    Reset late_fired when a card transitions phases, so the trigger
    can fire again if the card becomes late in the new phase.
    Called from CardService.transition_card() (Pitfall 6 prevention).
    expired_fired is NOT reset because pipe-level SLA is cumulative.
    """
    from baserow.contrib.pipe.automation.models import PipeAutomationConfig

    PipeAutomationConfig.objects.filter(card_id=card_id, pipe=pipe).update(late_fired=False)
