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

        from baserow.contrib.pipe.object_scopes import (
            CardObjectScopeType,
            PhaseObjectScopeType,
            PipeObjectScopeType,
        )

        object_scope_type_registry.register(PipeObjectScopeType())
        object_scope_type_registry.register(PhaseObjectScopeType())
        object_scope_type_registry.register(CardObjectScopeType())

        from baserow.contrib.pipe.operations import (
            CreateCardCommentOperationType,
            CreateCardOperationType,
            CreatePhaseOperationType,
            CreatePipeOperationType,
            DeleteCardOperationType,
            DeletePhaseOperationType,
            DeletePipeOperationType,
            ListCardCommentsOperationType,
            ListCardsOperationType,
            ListPhasesOperationType,
            ListPipesOperationType,
            MoveCardOperationType,
            ReadCardHistoryOperationType,
            ReadCardOperationType,
            ReadPhaseOperationType,
            ReadPipeOperationType,
            ReadStartFormOperationType,
            ReorderPhasesOperationType,
            RestoreCardOperationType,
            SubmitStartFormOperationType,
            UpdateCardOperationType,
            UpdatePhaseOperationType,
            UpdatePipeOperationType,
            UpdateStartFormOperationType,
        )

        operation_type_registry.register(ListPipesOperationType())
        operation_type_registry.register(CreatePipeOperationType())
        operation_type_registry.register(ReadPipeOperationType())
        operation_type_registry.register(UpdatePipeOperationType())
        operation_type_registry.register(DeletePipeOperationType())

        operation_type_registry.register(ListPhasesOperationType())
        operation_type_registry.register(CreatePhaseOperationType())
        operation_type_registry.register(ReadPhaseOperationType())
        operation_type_registry.register(UpdatePhaseOperationType())
        operation_type_registry.register(DeletePhaseOperationType())
        operation_type_registry.register(ReorderPhasesOperationType())

        operation_type_registry.register(ListCardsOperationType())
        operation_type_registry.register(CreateCardOperationType())
        operation_type_registry.register(ReadCardOperationType())
        operation_type_registry.register(UpdateCardOperationType())
        operation_type_registry.register(DeleteCardOperationType())
        operation_type_registry.register(RestoreCardOperationType())
        operation_type_registry.register(MoveCardOperationType())
        operation_type_registry.register(CreateCardCommentOperationType())
        operation_type_registry.register(ListCardCommentsOperationType())
        operation_type_registry.register(ReadCardHistoryOperationType())
        operation_type_registry.register(ReadStartFormOperationType())
        operation_type_registry.register(UpdateStartFormOperationType())
        operation_type_registry.register(SubmitStartFormOperationType())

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

        from baserow.contrib.pipe.registries import phase_rule_type_registry
        from baserow.contrib.pipe.rule_types import RequiredFieldRuleType

        phase_rule_type_registry.register(RequiredFieldRuleType())

        # --- Pipe Automation: Service types FIRST (must exist before node types call after_register) ---
        from baserow.core.services.registries import service_type_registry

        from baserow.contrib.pipe.automation.service_types import (
            PipeCardEntersPhaseTriggerServiceType,
            PipeCardLeavesPhaseTriggerServiceType,
            SLAExpiredTriggerServiceType,
            SLALateTriggerServiceType,
        )

        service_type_registry.register(PipeCardEntersPhaseTriggerServiceType())
        service_type_registry.register(PipeCardLeavesPhaseTriggerServiceType())

        # --- SLA Automation: Service types FIRST ---
        service_type_registry.register(SLALateTriggerServiceType())
        service_type_registry.register(SLAExpiredTriggerServiceType())

        # --- Pipe Automation: Node types SECOND (after_register calls start_listening) ---
        from baserow.contrib.automation.nodes.registries import (
            automation_node_type_registry,
        )

        from baserow.contrib.pipe.automation.node_types import (
            OnCardEntersPhaseTriggerNodeType,
            OnCardLeavesPhaseTriggerNodeType,
            SLAExpiredTriggerNodeType,
            SLALateTriggerNodeType,
        )

        automation_node_type_registry.register(OnCardEntersPhaseTriggerNodeType())
        automation_node_type_registry.register(OnCardLeavesPhaseTriggerNodeType())

        # --- SLA Automation: Node types SECOND ---
        automation_node_type_registry.register(SLALateTriggerNodeType())
        automation_node_type_registry.register(SLAExpiredTriggerNodeType())

        # --- Pipe Automation: Data provider ---
        from baserow.contrib.automation.data_providers.registries import (
            automation_data_provider_type_registry,
        )

        from baserow.contrib.pipe.automation.data_providers import (
            PipeCardDataProviderType,
        )

        automation_data_provider_type_registry.register(PipeCardDataProviderType())
