from django.db import models

from baserow.contrib.automation.nodes.models import AutomationTriggerNode


class OnCardEntersPhaseTriggerNode(AutomationTriggerNode):
    """Trigger node model for 'card enters phase' automations."""

    class Meta:
        pass


class OnCardLeavesPhaseTriggerNode(AutomationTriggerNode):
    """Trigger node model for 'card leaves phase' automations."""

    class Meta:
        pass


class PipeAutomationConfig(models.Model):
    """
    Per-card tracking of which SLA automations have already fired.
    Prevents re-firing on every SLA Celery poll cycle.
    Flags reset on phase transition (Pitfall 6 prevention).
    """

    card_id = models.PositiveIntegerField(db_index=True)
    pipe = models.ForeignKey(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="automation_configs"
    )
    late_fired = models.BooleanField(default=False)
    expired_fired = models.BooleanField(default=False)

    class Meta:
        unique_together = [("card_id", "pipe")]


class SLALateTriggerNode(AutomationTriggerNode):
    """Trigger node model for 'card SLA late' automations."""

    class Meta:
        pass


class SLAExpiredTriggerNode(AutomationTriggerNode):
    """Trigger node model for 'card SLA expired' automations."""

    class Meta:
        pass
