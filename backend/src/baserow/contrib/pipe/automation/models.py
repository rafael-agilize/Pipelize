from baserow.contrib.automation.nodes.models import AutomationTriggerNode


class OnCardEntersPhaseTriggerNode(AutomationTriggerNode):
    """Trigger node model for 'card enters phase' automations."""

    class Meta:
        pass


class OnCardLeavesPhaseTriggerNode(AutomationTriggerNode):
    """Trigger node model for 'card leaves phase' automations."""

    class Meta:
        pass
