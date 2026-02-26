from rest_framework.status import HTTP_400_BAD_REQUEST, HTTP_404_NOT_FOUND

ERROR_CARD_NOT_FOUND = (
    "ERROR_CARD_NOT_FOUND",
    HTTP_404_NOT_FOUND,
    "The requested card does not exist.",
)

ERROR_PHASE_RULE_VIOLATION = (
    "ERROR_PHASE_RULE_VIOLATION",
    HTTP_400_BAD_REQUEST,
    "One or more phase rules prevented the card from transitioning.",
)

ERROR_CARD_ALREADY_IN_PHASE = (
    "ERROR_CARD_ALREADY_IN_PHASE",
    HTTP_400_BAD_REQUEST,
    "The card is already in the specified phase.",
)

ERROR_COMMENT_NOT_FOUND = (
    "ERROR_COMMENT_NOT_FOUND",
    HTTP_404_NOT_FOUND,
    "The requested comment does not exist.",
)

ERROR_NESTED_REPLY_NOT_ALLOWED = (
    "ERROR_NESTED_REPLY_NOT_ALLOWED",
    HTTP_400_BAD_REQUEST,
    "Replies to replies are not allowed. Only one level of threading is supported.",
)
