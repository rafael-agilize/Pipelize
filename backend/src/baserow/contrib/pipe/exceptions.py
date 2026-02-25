"""
Exceptions for the Pipe application type.

Additional exceptions will be added as field types and models are implemented
in subsequent plans.
"""


class PipeDoesNotExist(Exception):
    """Raised when a Pipe application cannot be found."""


class PhaseNotEmptyError(Exception):
    """Raised when trying to delete a phase that still contains cards."""


class PhaseNotFoundError(Exception):
    """Raised when a phase with the given ID does not exist."""


class CardNotFoundError(Exception):
    """Raised when a card with the given ID does not exist."""


class CardAlreadyInPhaseError(Exception):
    """Raised when trying to move a card to the phase it is already in."""


class NestedReplyNotAllowedError(Exception):
    """Raised when trying to create a reply to a reply (nested threading)."""


class CommentNotFoundError(Exception):
    """Raised when a comment with the given ID does not exist."""
