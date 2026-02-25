from rest_framework.status import HTTP_400_BAD_REQUEST, HTTP_404_NOT_FOUND

ERROR_CARD_NOT_FOUND = (
    "ERROR_CARD_NOT_FOUND",
    HTTP_404_NOT_FOUND,
    "The requested card does not exist.",
)

ERROR_CARD_ALREADY_IN_PHASE = (
    "ERROR_CARD_ALREADY_IN_PHASE",
    HTTP_400_BAD_REQUEST,
    "The card is already in the specified phase.",
)
