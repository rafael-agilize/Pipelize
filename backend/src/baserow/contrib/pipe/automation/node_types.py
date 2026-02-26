from baserow.contrib.automation.nodes.node_types import AutomationNodeTriggerType

from baserow.contrib.pipe.automation.models import (
    OnCardEntersPhaseTriggerNode,
    OnCardLeavesPhaseTriggerNode,
)
from baserow.contrib.pipe.automation.service_types import (
    PipeCardEntersPhaseTriggerServiceType,
    PipeCardLeavesPhaseTriggerServiceType,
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
