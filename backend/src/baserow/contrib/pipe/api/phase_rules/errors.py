from rest_framework.status import HTTP_400_BAD_REQUEST, HTTP_404_NOT_FOUND

ERROR_PHASE_RULE_NOT_FOUND = (
    "ERROR_PHASE_RULE_NOT_FOUND",
    HTTP_404_NOT_FOUND,
    "The requested phase rule does not exist.",
)

ERROR_PHASE_RULE_VIOLATION = (
    "ERROR_PHASE_RULE_VIOLATION",
    HTTP_400_BAD_REQUEST,
    "One or more phase rules prevent this card from transitioning.",
)
