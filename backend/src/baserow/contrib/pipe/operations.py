from abc import ABC

from baserow.core.registries import OperationType


class PipeOperationType(OperationType, ABC):
    context_scope_name = "pipe"


class ListPipesOperationType(PipeOperationType):
    type = "pipe.list_pipes"
    object_scope_name = "application"


class CreatePipeOperationType(PipeOperationType):
    type = "pipe.create_pipe"
    object_scope_name = "application"


class ReadPipeOperationType(PipeOperationType):
    type = "pipe.read_pipe"
    object_scope_name = "pipe"


class UpdatePipeOperationType(PipeOperationType):
    type = "pipe.update_pipe"
    object_scope_name = "pipe"


class DeletePipeOperationType(PipeOperationType):
    type = "pipe.delete_pipe"
    object_scope_name = "pipe"
