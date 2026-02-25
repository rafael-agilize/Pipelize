from django.db.models import Q, QuerySet

from baserow.contrib.pipe.models import Card, Phase, Pipe
from baserow.core.object_scopes import (
    ApplicationObjectScopeType,
    WorkspaceObjectScopeType,
)
from baserow.core.registries import ObjectScopeType, object_scope_type_registry


class PipeObjectScopeType(ObjectScopeType):
    type = "pipe"
    model_class = Pipe

    def get_parent_scope(self):
        return object_scope_type_registry.get("application")

    def get_base_queryset(self, include_trash: bool = False) -> QuerySet:
        return super().get_base_queryset(include_trash)

    def get_enhanced_queryset(self, include_trash: bool = False) -> QuerySet:
        return self.get_base_queryset(include_trash).select_related("workspace")

    def get_filter_for_scope_type(self, scope_type, scopes):
        if scope_type.type == WorkspaceObjectScopeType.type:
            return Q(workspace__in=[s.id for s in scopes])
        if scope_type.type == ApplicationObjectScopeType.type:
            return Q(id__in=[s.id for s in scopes])
        if scope_type.type == self.type:
            return Q(id__in=[s.id for s in scopes])

        raise TypeError("The given type is not handled.")


class PhaseObjectScopeType(ObjectScopeType):
    type = "pipe_phase"
    model_class = Phase

    def get_parent_scope(self):
        return object_scope_type_registry.get("pipe")

    def get_base_queryset(self, include_trash: bool = False) -> QuerySet:
        return super().get_base_queryset(include_trash).filter(
            pipe__workspace__isnull=False
        )

    def get_enhanced_queryset(self, include_trash: bool = False) -> QuerySet:
        return self.get_base_queryset(include_trash).select_related(
            "pipe", "pipe__workspace"
        )

    def get_filter_for_scope_type(self, scope_type, scopes):
        if scope_type.type == WorkspaceObjectScopeType.type:
            return Q(pipe__workspace__in=[s.id for s in scopes])
        if scope_type.type == "application" or scope_type.type == "pipe":
            return Q(pipe__in=[s.id for s in scopes])
        raise TypeError("The given type is not handled.")


class CardObjectScopeType(ObjectScopeType):
    type = "pipe_card"
    model_class = Card

    def get_parent_scope(self):
        return object_scope_type_registry.get("pipe_phase")

    def get_base_queryset(self, include_trash: bool = False) -> QuerySet:
        qs = super().get_base_queryset(include_trash)
        if not include_trash:
            qs = qs.filter(trashed=False)
        return qs.filter(pipe__workspace__isnull=False)

    def get_enhanced_queryset(self, include_trash: bool = False) -> QuerySet:
        return self.get_base_queryset(include_trash).select_related(
            "pipe", "pipe__workspace", "current_phase"
        )

    def get_filter_for_scope_type(self, scope_type, scopes):
        if scope_type.type == WorkspaceObjectScopeType.type:
            return Q(pipe__workspace__in=[s.id for s in scopes])
        if scope_type.type == "application" or scope_type.type == "pipe":
            return Q(pipe__in=[s.id for s in scopes])
        if scope_type.type == "pipe_phase":
            return Q(current_phase__in=[s.id for s in scopes])
        raise TypeError("The given type is not handled.")
