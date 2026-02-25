from django.apps import AppConfig


class PipeConfig(AppConfig):
    name = "baserow.contrib.pipe"

    def ready(self):
        from baserow.core.registries import (
            application_type_registry,
            object_scope_type_registry,
            operation_type_registry,
        )
        from baserow.ws.registries import page_registry

        from .application_types import PipeApplicationType

        application_type_registry.register(PipeApplicationType())

        from baserow.contrib.pipe.object_scopes import PipeObjectScopeType

        object_scope_type_registry.register(PipeObjectScopeType())

        from baserow.contrib.pipe.operations import (
            CreatePipeOperationType,
            DeletePipeOperationType,
            ListPipesOperationType,
            ReadPipeOperationType,
            UpdatePipeOperationType,
        )

        operation_type_registry.register(ListPipesOperationType())
        operation_type_registry.register(CreatePipeOperationType())
        operation_type_registry.register(ReadPipeOperationType())
        operation_type_registry.register(UpdatePipeOperationType())
        operation_type_registry.register(DeletePipeOperationType())

        from baserow.contrib.database.fields.registries import field_type_registry

        from .fields.field_types import (
            AssigneeSelectFieldType,
            CNPJFieldType,
            CPFFieldType,
            ConnectorFieldType,
            CurrencyFieldType,
        )

        field_type_registry.register(CurrencyFieldType())
        field_type_registry.register(AssigneeSelectFieldType())
        field_type_registry.register(CPFFieldType())
        field_type_registry.register(CNPJFieldType())
        field_type_registry.register(ConnectorFieldType())

        from .ws.pages import PipePageType

        page_registry.register(PipePageType())

        from .ws import signals as pipe_ws_signals  # noqa: F401

        from baserow.core.trash.registries import trash_item_type_registry

        from .trash_types import CardTrashableItemType

        trash_item_type_registry.register(CardTrashableItemType())
