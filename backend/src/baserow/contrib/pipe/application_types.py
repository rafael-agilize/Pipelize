from decimal import Decimal

from django.core.files.storage import Storage
from django.db import transaction
from django.db.transaction import Atomic
from django.urls import include, path

from baserow.contrib.pipe.models import Pipe
from baserow.contrib.pipe.types import PipeDict
from baserow.core.models import Application, Workspace
from baserow.core.registries import ApplicationType, ImportExportConfig
from baserow.core.storage import ExportZipFile
from baserow.core.utils import ChildProgressBuilder


class PipeApplicationType(ApplicationType):
    type = "pipe"
    model_class = Pipe
    serializer_field_names = ["name", "description"]
    allowed_fields = ["description"]

    def init_application(self, user, application: Pipe) -> None:
        """
        Called when init_with_data=True. Creates default phases.
        Also called from after_create to ensure defaults always exist.
        """

        from baserow.contrib.pipe.handler import PhaseHandler

        PhaseHandler.create_default_phases(user=user, pipe=application)

    def after_create(self, instance, values):
        """
        Always called after pipe creation. Ensures default phases exist
        even when init_with_data=False.
        """

        from baserow.contrib.pipe.models import Phase

        pipe = instance.specific
        if not Phase.objects.filter(pipe=pipe).exists():
            from baserow.contrib.pipe.handler import PhaseHandler

            PhaseHandler.create_default_phases(user=None, pipe=pipe)

    def get_api_urls(self):
        from .api import urls as api_urls

        return [
            path("pipe/", include(api_urls, namespace=self.type)),
        ]

    def export_safe_transaction_context(self, application: Application) -> Atomic:
        return transaction.atomic()

    def export_serialized(
        self,
        pipe: Pipe,
        import_export_config: ImportExportConfig,
        files_zip: ExportZipFile | None = None,
        storage: Storage | None = None,
        progress_builder: ChildProgressBuilder | None = None,
    ) -> PipeDict:
        """
        Exports the pipe application type to a serialized format that can later
        be imported via the `import_serialized`. Includes phases, cards, card
        comments, and card history.
        """

        from baserow.contrib.pipe.models import Card, CardComment, CardPhaseHistory, Phase

        serialized_pipe = super().export_serialized(
            pipe,
            import_export_config,
            files_zip=files_zip,
            storage=storage,
            progress_builder=progress_builder,
        )

        serialized = PipeDict(
            description=pipe.description,
            **serialized_pipe,
        )

        serialized["phases"] = [
            {
                "id": p.id,
                "name": p.name,
                "order": p.order,
                "is_done_phase": p.is_done_phase,
                "field_visibility": p.field_visibility,
            }
            for p in Phase.objects.filter(pipe=pipe).order_by("order")
        ]

        serialized["cards"] = [
            {
                "id": c.id,
                "card_number": c.card_number,
                "current_phase_id": c.current_phase_id,
                "data": c.data,
                "created_by_id": c.created_by_id,
                "order": str(c.order),
            }
            for c in Card.objects.filter(pipe=pipe, trashed=False).order_by("card_number")
        ]

        serialized["next_card_number"] = pipe.next_card_number

        serialized["card_comments"] = [
            {
                "id": cc.id,
                "card_id": cc.card_id,
                "user_id": cc.user_id,
                "message": cc.message,
                "parent_id": cc.parent_id,
                "created_on": cc.created_on.isoformat(),
            }
            for cc in CardComment.objects.filter(
                card__pipe=pipe, trashed=False
            ).order_by("created_on")
        ]

        serialized["card_history"] = [
            {
                "id": h.id,
                "card_id": h.card_id,
                "user_id": h.user_id,
                "user_name": h.user_name,
                "event_type": h.event_type,
                "timestamp": h.timestamp.isoformat(),
                "metadata": h.metadata,
            }
            for h in CardPhaseHistory.objects.filter(card__pipe=pipe).order_by("timestamp")
        ]

        return serialized

    def import_serialized(
        self,
        workspace: Workspace,
        serialized_values: dict[str, any],
        import_export_config: ImportExportConfig,
        id_mapping: dict[str, dict[int, int]],
        files_zip: ExportZipFile | None = None,
        storage: Storage | None = None,
        cache: dict[str, any] | None = None,
        progress_builder: ChildProgressBuilder | None = None,
    ) -> Application:
        """
        Imports a pipe application exported by the `export_serialized` method.
        Recreates all phases, cards, comments, and history with proper id_mapping.
        """

        from baserow.contrib.pipe.models import Card, CardComment, CardPhaseHistory, Phase

        application = super().import_serialized(
            workspace,
            serialized_values,
            import_export_config,
            id_mapping,
            files_zip,
            storage,
            progress_builder,
        )

        pipe = application.specific

        if description := serialized_values.pop("description", ""):
            pipe.description = description

        # Update next_card_number
        pipe.next_card_number = serialized_values.get("next_card_number", 1)
        pipe.save(update_fields=["description", "next_card_number"])

        # Create phases with id_mapping
        id_mapping.setdefault("pipe_phases", {})
        for phase_data in serialized_values.get("phases", []):
            old_id = phase_data["id"]
            phase = Phase.objects.create(
                pipe=pipe,
                name=phase_data["name"],
                order=phase_data["order"],
                is_done_phase=phase_data.get("is_done_phase", False),
                field_visibility=phase_data.get("field_visibility", {}),
            )
            id_mapping["pipe_phases"][old_id] = phase.id

        # Create cards with id_mapping
        id_mapping.setdefault("pipe_cards", {})
        for card_data in serialized_values.get("cards", []):
            old_id = card_data["id"]
            new_phase_id = id_mapping["pipe_phases"].get(card_data["current_phase_id"])
            if new_phase_id is None:
                continue  # Skip cards with unmapped phases
            card = Card.objects.create(
                pipe=pipe,
                current_phase_id=new_phase_id,
                card_number=card_data["card_number"],
                data=card_data["data"],
                order=Decimal(card_data.get("order", "1.0")),
            )
            id_mapping["pipe_cards"][old_id] = card.id

        # Create card comments with id_mapping
        # Parent comments are imported first (ordered by created_on in export)
        id_mapping.setdefault("pipe_comments", {})
        for comment_data in serialized_values.get("card_comments", []):
            new_card_id = id_mapping["pipe_cards"].get(comment_data["card_id"])
            if not new_card_id:
                continue
            new_parent_id = None
            if comment_data.get("parent_id"):
                new_parent_id = id_mapping["pipe_comments"].get(comment_data["parent_id"])
            comment = CardComment.objects.create(
                card_id=new_card_id,
                message=comment_data["message"],
                parent_id=new_parent_id,
            )
            id_mapping["pipe_comments"][comment_data["id"]] = comment.id

        # Create card history entries with phase ID remapping in metadata
        for history_data in serialized_values.get("card_history", []):
            new_card_id = id_mapping["pipe_cards"].get(history_data["card_id"])
            if not new_card_id:
                continue
            # Remap phase IDs in metadata
            metadata = history_data["metadata"].copy()
            for key in ("phase_id", "from_phase_id", "to_phase_id"):
                if key in metadata:
                    metadata[key] = id_mapping["pipe_phases"].get(
                        metadata[key], metadata[key]
                    )
            CardPhaseHistory.objects.create(
                card_id=new_card_id,
                user_id=history_data.get("user_id"),
                user_name=history_data.get("user_name", ""),
                event_type=history_data["event_type"],
                metadata=metadata,
            )

        return application
