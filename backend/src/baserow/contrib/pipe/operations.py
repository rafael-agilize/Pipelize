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


# Phase operation types
# Context for list/create/reorder is "pipe" (they act on the pipe level)
# Context for read/update/delete is "pipe_phase" (they act on a specific phase)

class ListPhasesOperationType(PipeOperationType):
    type = "pipe.phase.list"
    object_scope_name = "pipe_phase"


class CreatePhaseOperationType(PipeOperationType):
    type = "pipe.phase.create"
    object_scope_name = "pipe_phase"


class ReorderPhasesOperationType(PipeOperationType):
    type = "pipe.phase.reorder"
    object_scope_name = "pipe"


class PhaseOperationType(OperationType, ABC):
    context_scope_name = "pipe_phase"


class ReadPhaseOperationType(PhaseOperationType):
    type = "pipe.phase.read"
    object_scope_name = "pipe_phase"


class UpdatePhaseOperationType(PhaseOperationType):
    type = "pipe.phase.update"
    object_scope_name = "pipe_phase"


class DeletePhaseOperationType(PhaseOperationType):
    type = "pipe.phase.delete"
    object_scope_name = "pipe_phase"


# Card operation types
# Context for list/create is "pipe_phase" (they act on the phase level)
# Context for read/update/delete/move/comment/history is "pipe_card"

class PhaseCardOperationType(OperationType, ABC):
    context_scope_name = "pipe_phase"


class ListCardsOperationType(PhaseCardOperationType):
    type = "pipe.card.list"
    object_scope_name = "pipe_card"


class CreateCardOperationType(PhaseCardOperationType):
    type = "pipe.card.create"
    object_scope_name = "pipe_card"


class CardOperationType(OperationType, ABC):
    context_scope_name = "pipe_card"


class ReadCardOperationType(CardOperationType):
    type = "pipe.card.read"
    object_scope_name = "pipe_card"


class UpdateCardOperationType(CardOperationType):
    type = "pipe.card.update"
    object_scope_name = "pipe_card"


class DeleteCardOperationType(CardOperationType):
    type = "pipe.card.delete"
    object_scope_name = "pipe_card"


class RestoreCardOperationType(CardOperationType):
    type = "pipe.card.restore"
    object_scope_name = "pipe_card"


class MoveCardOperationType(CardOperationType):
    type = "pipe.card.move"
    object_scope_name = "pipe_card"


class CreateCardCommentOperationType(CardOperationType):
    type = "pipe.card.comment.create"
    object_scope_name = "pipe_card"


class ListCardCommentsOperationType(CardOperationType):
    type = "pipe.card.comment.list"
    object_scope_name = "pipe_card"


class ReadCardHistoryOperationType(CardOperationType):
    type = "pipe.card.history.read"
    object_scope_name = "pipe_card"


# Start Form operation types
# Context is "pipe" — the start form is pipe-scoped (one per pipe)

class ReadStartFormOperationType(PipeOperationType):
    type = "pipe.start_form.read"
    object_scope_name = "pipe"


class UpdateStartFormOperationType(PipeOperationType):
    type = "pipe.start_form.update"
    object_scope_name = "pipe"


class SubmitStartFormOperationType(PipeOperationType):
    type = "pipe.start_form.submit"
    object_scope_name = "pipe"
