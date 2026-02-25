from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from baserow.api.decorators import map_exceptions, validate_body
from baserow.api.schemas import get_error_schema
from baserow.contrib.pipe.exceptions import (
    CardAlreadyInPhaseError,
    CardNotFoundError,
    PhaseNotFoundError,
)
from baserow.contrib.pipe.handler import CardHandler, PhaseHandler
from baserow.contrib.pipe.models import Pipe
from baserow.contrib.pipe.service import CardService

from .errors import ERROR_CARD_ALREADY_IN_PHASE, ERROR_CARD_NOT_FOUND
from .serializers import (
    CardPhaseHistorySerializer,
    CardSerializer,
    CreateCardSerializer,
    MoveCardSerializer,
    UpdateCardSerializer,
)


class CardListView(APIView):
    """Lists cards in a phase and creates new cards."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="pipe_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the pipe.",
            ),
            OpenApiParameter(
                name="phase_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the phase to list cards for.",
            ),
        ],
        tags=["Pipe cards"],
        operation_id="list_pipe_phase_cards",
        description="Lists all non-trashed cards in the given phase, ordered by position.",
        responses={
            200: CardSerializer(many=True),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PIPE_DOES_NOT_EXIST"]),
        },
    )
    def get(self, request, pipe_id: int, phase_id: int):
        """List all cards in the given phase."""

        try:
            pipe = Pipe.objects.get(pk=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=404,
            )

        try:
            phase = PhaseHandler.get_phase(phase_id)
        except PhaseNotFoundError:
            return Response(
                {"error": "ERROR_PHASE_NOT_FOUND", "detail": "The phase does not exist."},
                status=404,
            )

        if phase.pipe_id != pipe.pk:
            return Response(
                {"error": "ERROR_PHASE_NOT_FOUND", "detail": "The phase does not belong to this pipe."},
                status=404,
            )

        cards = CardHandler.list_cards(phase=phase)
        serializer = CardSerializer(cards, many=True)
        return Response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="pipe_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the pipe.",
            ),
            OpenApiParameter(
                name="phase_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the phase to create the card in.",
            ),
        ],
        tags=["Pipe cards"],
        operation_id="create_pipe_card",
        description=(
            "Creates a new card in the given phase. The card receives a sequential "
            "card number unique within the pipe (race-condition-safe)."
        ),
        request=CreateCardSerializer,
        responses={
            200: CardSerializer,
            400: get_error_schema(["ERROR_REQUEST_BODY_VALIDATION"]),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PIPE_DOES_NOT_EXIST"]),
        },
    )
    @validate_body(CreateCardSerializer)
    def post(self, request, data: dict, pipe_id: int, phase_id: int):
        """Create a new card in the given phase."""

        try:
            pipe = Pipe.objects.get(pk=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=404,
            )

        try:
            phase = PhaseHandler.get_phase(phase_id)
        except PhaseNotFoundError:
            return Response(
                {"error": "ERROR_PHASE_NOT_FOUND", "detail": "The phase does not exist."},
                status=404,
            )

        if phase.pipe_id != pipe.pk:
            return Response(
                {"error": "ERROR_PHASE_NOT_FOUND", "detail": "The phase does not belong to this pipe."},
                status=404,
            )

        card = CardHandler.create_card(
            user=request.user,
            pipe=pipe,
            phase=phase,
            data=data.get("data", {}),
        )
        serializer = CardSerializer(card)
        return Response(serializer.data)


class CardView(APIView):
    """Retrieves and updates a single card."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="card_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the card to retrieve.",
            )
        ],
        tags=["Pipe cards"],
        operation_id="get_pipe_card",
        description="Retrieves the card with the given card_id.",
        responses={
            200: CardSerializer,
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_CARD_NOT_FOUND"]),
        },
    )
    @map_exceptions({CardNotFoundError: ERROR_CARD_NOT_FOUND})
    def get(self, request, card_id: int):
        """Retrieve a single card by ID."""

        card = CardHandler.get_card(card_id)
        serializer = CardSerializer(card)
        return Response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="card_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the card to update.",
            )
        ],
        tags=["Pipe cards"],
        operation_id="update_pipe_card",
        description=(
            "Updates the card's field data. Provided field values are merged into "
            "the existing data (partial update). An audit trail entry is created."
        ),
        request=UpdateCardSerializer,
        responses={
            200: CardSerializer,
            400: get_error_schema(["ERROR_REQUEST_BODY_VALIDATION"]),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_CARD_NOT_FOUND"]),
        },
    )
    @map_exceptions({CardNotFoundError: ERROR_CARD_NOT_FOUND})
    @validate_body(UpdateCardSerializer)
    def patch(self, request, data: dict, card_id: int):
        """Update a card's field data (partial merge)."""

        card = CardHandler.get_card(card_id)
        card = CardHandler.update_card(user=request.user, card=card, data=data["data"])
        serializer = CardSerializer(card)
        return Response(serializer.data)


class CardMoveView(APIView):
    """Moves a card to a different phase."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="card_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the card to move.",
            )
        ],
        tags=["Pipe cards"],
        operation_id="move_pipe_card",
        description=(
            "Moves the card to a different phase using select_for_update locking "
            "to prevent race conditions. An audit trail entry is created."
        ),
        request=MoveCardSerializer,
        responses={
            200: CardSerializer,
            400: get_error_schema(["ERROR_CARD_ALREADY_IN_PHASE", "ERROR_REQUEST_BODY_VALIDATION"]),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_CARD_NOT_FOUND"]),
        },
    )
    @map_exceptions(
        {
            CardNotFoundError: ERROR_CARD_NOT_FOUND,
            CardAlreadyInPhaseError: ERROR_CARD_ALREADY_IN_PHASE,
        }
    )
    @validate_body(MoveCardSerializer)
    def post(self, request, data: dict, card_id: int):
        """Move a card to the specified phase."""

        to_phase_id = data["to_phase_id"]

        try:
            to_phase = PhaseHandler.get_phase(to_phase_id)
        except PhaseNotFoundError:
            return Response(
                {"error": "ERROR_PHASE_NOT_FOUND", "detail": "The destination phase does not exist."},
                status=404,
            )

        card = CardService.transition_card(
            user=request.user, card_id=card_id, to_phase=to_phase
        )
        serializer = CardSerializer(card)
        return Response(serializer.data)


class CardHistoryView(APIView):
    """Returns the audit trail for a card."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="card_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the card to retrieve history for.",
            )
        ],
        tags=["Pipe cards"],
        operation_id="get_pipe_card_history",
        description=(
            "Returns the immutable audit trail for the card in reverse chronological "
            "order. Entries are never modified or deleted once created."
        ),
        responses={
            200: CardPhaseHistorySerializer(many=True),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_CARD_NOT_FOUND"]),
        },
    )
    @map_exceptions({CardNotFoundError: ERROR_CARD_NOT_FOUND})
    def get(self, request, card_id: int):
        """Retrieve audit trail for a single card."""

        card = CardHandler.get_card(card_id)
        history = card.history.all()
        serializer = CardPhaseHistorySerializer(history, many=True)
        return Response(serializer.data)
