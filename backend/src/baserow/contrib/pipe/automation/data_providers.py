from typing import List

from baserow.contrib.automation.data_providers.data_provider_types import (
    AutomationDataProviderType,
)


class PipeCardDataProviderType(AutomationDataProviderType):
    """
    Data provider that exposes pipe card context as template variables in automation
    action nodes.

    Resolves template variables like:
      get("pipe_card.card.card_number")
      get("pipe_card.phase.name")
      get("pipe_card.from_phase.id")
      get("pipe_card.to_phase.name")
      get("pipe_card.pipe.id")
    """

    type = "pipe_card"

    def get_data_chunk(self, dispatch_context, path: List[str]):
        """
        Resolves a path into the event payload stored in dispatch_context.

        :param dispatch_context: AutomationDispatchContext carrying event_payload.
        :param path: List of path segments, e.g. ["card", "card_number"].
        :return: The value at the resolved path, or None if not found.
        """
        payload = dispatch_context.event_payload or {}
        current = payload
        for part in path:
            if isinstance(current, dict):
                current = current.get(part)
            else:
                return None
            if current is None:
                return None
        return current
