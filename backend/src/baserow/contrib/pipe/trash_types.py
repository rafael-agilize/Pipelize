from baserow.core.trash.registries import TrashableItemType

from .models import Card, CardPhaseHistory
from .signals import card_restored


class CardTrashableItemType(TrashableItemType):
    """
    Allows Card instances to be trashed and restored via Baserow's trash system.
    The card is identified by its ID; the parent is the Pipe application.
    """

    type = "pipe_card"
    model_class = Card

    @property
    def requires_parent_id(self):
        return True

    def get_parent(self, trashed_item):
        return trashed_item.pipe

    def get_name(self, trashed_item):
        return f"#{trashed_item.card_number}"

    def restore(self, trashed_item, trash_entry):
        super().restore(trashed_item, trash_entry)
        CardPhaseHistory.objects.create(
            card=trashed_item,
            event_type="restored",
            user_id=trash_entry.user_who_trashed_id,
            user_name=(
                str(trash_entry.user_who_trashed)
                if trash_entry.user_who_trashed
                else ""
            ),
        )
        card_restored.send(self.__class__, card=trashed_item)

    def permanently_delete_item(self, trashed_item, trash_item_lookup_cache=None):
        trashed_item.delete()

    def get_restore_operation_type(self):
        return "pipe.card.restore"
