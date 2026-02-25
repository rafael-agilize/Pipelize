from rest_framework.status import HTTP_400_BAD_REQUEST, HTTP_404_NOT_FOUND

ERROR_PHASE_NOT_FOUND = (
    "ERROR_PHASE_NOT_FOUND",
    HTTP_404_NOT_FOUND,
    "The requested phase does not exist.",
)

ERROR_PHASE_NOT_EMPTY = (
    "ERROR_PHASE_NOT_EMPTY",
    HTTP_400_BAD_REQUEST,
    "The phase cannot be deleted because it still contains cards. "
    "Move or delete all cards first.",
)
