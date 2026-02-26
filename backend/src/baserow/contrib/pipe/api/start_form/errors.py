from rest_framework.status import HTTP_404_NOT_FOUND, HTTP_409_CONFLICT

ERROR_START_FORM_NOT_FOUND = (
    "ERROR_START_FORM_NOT_FOUND",
    HTTP_404_NOT_FOUND,
    "The requested start form does not exist.",
)
ERROR_START_FORM_DISABLED = (
    "ERROR_START_FORM_DISABLED",
    HTTP_409_CONFLICT,
    "This start form is not currently accepting submissions.",
)
ERROR_NO_PHASE_AVAILABLE = (
    "ERROR_NO_PHASE_AVAILABLE",
    HTTP_409_CONFLICT,
    "The pipe has no phases configured. Cannot create a card.",
)
