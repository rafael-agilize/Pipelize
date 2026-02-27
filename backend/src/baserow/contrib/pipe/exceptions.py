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


class PhaseRuleViolationError(Exception):
    """
    Raised when one or more phase rules prevent a card from transitioning.

    Carries a structured payload with details on each failed rule.
    """

    def __init__(self, failed_rules: list):
        self.failed_rules = failed_rules
        count = len(failed_rules)
        super().__init__(f"Phase rule violation: {count} rule(s) failed")


class PhaseRuleNotFoundError(Exception):
    """Raised when a phase rule with the given ID does not exist."""


class StartFormNotFoundError(Exception):
    """Raised when a StartForm cannot be found."""


class StartFormDisabledError(Exception):
    """Raised when submitting to a disabled (non-public) start form via public endpoint."""


class NoPhaseAvailableError(Exception):
    """Raised when a pipe has no phases configured (cannot create card)."""


class PipeFieldNotFoundError(Exception):
    """Raised when a PipeField with the given ID does not exist."""
