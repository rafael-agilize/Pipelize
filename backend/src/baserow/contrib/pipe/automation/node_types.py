from baserow.contrib.automation.nodes.node_types import AutomationNodeTriggerType

from baserow.contrib.pipe.automation.models import (
    OnCardEntersPhaseTriggerNode,
    OnCardLeavesPhaseTriggerNode,
    SLAExpiredTriggerNode,
    SLALateTriggerNode,
)
from baserow.contrib.pipe.automation.service_types import (
    PipeCardEntersPhaseTriggerServiceType,
    PipeCardLeavesPhaseTriggerServiceType,
    SLAExpiredTriggerServiceType,
    SLALateTriggerServiceType,
)


class OnCardEntersPhaseTriggerNodeType(AutomationNodeTriggerType):
    """Node type for 'card enters phase' trigger."""

    type = "pipe_card_enters_phase"
    model_class = OnCardEntersPhaseTriggerNode
    service_type = PipeCardEntersPhaseTriggerServiceType.type


class OnCardLeavesPhaseTriggerNodeType(AutomationNodeTriggerType):
    """Node type for 'card leaves phase' trigger."""

    type = "pipe_card_leaves_phase"
    model_class = OnCardLeavesPhaseTriggerNode
    service_type = PipeCardLeavesPhaseTriggerServiceType.type


class SLALateTriggerNodeType(AutomationNodeTriggerType):
    """Node type for 'card SLA late' trigger."""

    type = "sla_card_late"
    model_class = SLALateTriggerNode
    service_type = SLALateTriggerServiceType.type


class SLAExpiredTriggerNodeType(AutomationNodeTriggerType):
    """Node type for 'card SLA expired' trigger."""

    type = "sla_card_expired"
    model_class = SLAExpiredTriggerNode
    service_type = SLAExpiredTriggerServiceType.type
