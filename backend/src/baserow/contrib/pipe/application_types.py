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
        Called after a new pipe application is created. Creates the three default
        phases: To Do, In Progress, Done.

        :param user: The user that created the pipe.
        :param application: The newly created Pipe instance.
        """

        from baserow.contrib.pipe.handler import PhaseHandler

        PhaseHandler.create_default_phases(user=user, pipe=application)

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
        be imported via the `import_serialized`.
        """

        serialized_pipe = super().export_serialized(
            pipe,
            import_export_config,
            files_zip=files_zip,
            storage=storage,
            progress_builder=progress_builder,
        )

        return PipeDict(
            description=pipe.description,
            **serialized_pipe,
        )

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
        """

        application = super().import_serialized(
            workspace,
            serialized_values,
            import_export_config,
            id_mapping,
            files_zip,
            storage,
            progress_builder,
        )

        if description := serialized_values.pop("description", ""):
            application.description = description
            application.save()

        return application
