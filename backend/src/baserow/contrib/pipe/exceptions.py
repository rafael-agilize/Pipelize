"""
Exceptions for the Pipe application type.

Additional exceptions will be added as field types and models are implemented
in subsequent plans.
"""


class PipeDoesNotExist(Exception):
    """Raised when a Pipe application cannot be found."""
