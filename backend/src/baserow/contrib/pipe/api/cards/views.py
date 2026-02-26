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
    CommentNotFoundError,
    NestedReplyNotAllowedError,
    PhaseNotFoundError,
    PhaseRuleViolationError,
)
from baserow.contrib.pipe.handler import CardCommentHandler, CardHandler, PhaseHandler
from baserow.contrib.pipe.models import CardComment, Phase, Pipe
from baserow.contrib.pipe.operations import (
    CreateCardCommentOperationType,
    CreateCardOperationType,
    DeleteCardOperationType,
    ListCardCommentsOperationType,
    ListCardsOperationType,
    MoveCardOperationType,
    ReadCardHistoryOperationType,
    ReadCardOperationType,
    UpdateCardOperationType,
)
from baserow.contrib.pipe.service import CardService
from baserow.core.handler import CoreHandler

from .errors import (
    ERROR_CARD_ALREADY_IN_PHASE,
    ERROR_CARD_NOT_FOUND,
    ERROR_COMMENT_NOT_FOUND,
    ERROR_NESTED_REPLY_NOT_ALLOWED,
    ERROR_PHASE_RULE_VIOLATION,
)
from .serializers import (
    CardCommentSerializer,
    CardPhaseHistorySerializer,
    CardSerializer,
    CreateCardSerializer,
    CreateCommentSerializer,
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
        """List all cards in the given phase with optional filter and sort."""

        try:
            pipe = Pipe.objects.get(pk=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=404,
            )

        try:
            phase = Phase.objects.select_related("pipe", "pipe__workspace").get(
                pk=phase_id, pipe_id=pipe_id
            )
        except Phase.DoesNotExist:
            return Response(
                {"error": "ERROR_PHASE_NOT_FOUND", "detail": "The phase does not exist."},
                status=404,
            )

        CoreHandler().check_permissions(
            request.user,
            ListCardsOperationType.type,
            workspace=phase.pipe.workspace,
            context=phase,
        )

        from baserow.contrib.pipe.models import Card

        qs = Card.objects.filter(current_phase=phase, trashed=False)

        # Filter: Django JSONField lookups (NOT AdHocFilters — those require
        # GeneratedTableModel with real columns, not JSONField).
        # Query params: ?filter__<key>=<value> or ?filter__<key>__contains=<value>
        # Supported operators: exact (default), contains, icontains, isnull
        for param, value in request.GET.items():
            if param.startswith("filter__"):
                # Translate filter__priority=value → data__priority=value
                # Translate filter__priority__contains=x → data__priority__contains=x
                json_path = param.replace("filter__", "data__", 1)
                if json_path.endswith("__isnull"):
                    value = value.lower() == "true"
                qs = qs.filter(**{json_path: value})

        # Sort: system fields + JSONField paths
        sort_field = request.GET.get("order_by", "order")
        allowed_system = ("card_number", "created_on", "updated_on", "order")
        sort_key = sort_field.lstrip("-")
        if sort_key in allowed_system:
            qs = qs.order_by(sort_field)
        elif sort_key.startswith("data__"):
            # Sort by JSONField value: order_by=data__score or -data__score
            qs = qs.order_by(sort_field)

        serializer = CardSerializer(qs, many=True)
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
            phase = Phase.objects.select_related("pipe", "pipe__workspace").get(
                pk=phase_id, pipe_id=pipe_id
            )
        except Phase.DoesNotExist:
            return Response(
                {"error": "ERROR_PHASE_NOT_FOUND", "detail": "The phase does not exist."},
                status=404,
            )

        CoreHandler().check_permissions(
            request.user,
            CreateCardOperationType.type,
            workspace=phase.pipe.workspace,
            context=phase,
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
        CoreHandler().check_permissions(
            request.user,
            ReadCardOperationType.type,
            workspace=card.pipe.workspace,
            context=card,
        )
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
        CoreHandler().check_permissions(
            request.user,
            UpdateCardOperationType.type,
            workspace=card.pipe.workspace,
            context=card,
        )
        card = CardHandler.update_card(user=request.user, card=card, data=data["data"])
        serializer = CardSerializer(card)
        return Response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="card_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the card to soft-delete.",
            )
        ],
        tags=["Pipe cards"],
        operation_id="delete_pipe_card",
        description=(
            "Soft-deletes a card via Baserow's trash system. The card disappears from "
            "the phase card list but can be restored from the workspace trash. "
            "An audit trail entry is created and the card's history is preserved."
        ),
        responses={
            204: None,
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_CARD_NOT_FOUND"]),
        },
    )
    @map_exceptions({CardNotFoundError: ERROR_CARD_NOT_FOUND})
    def delete(self, request, card_id: int):
        """Soft-delete a card using the trash system."""

        card = CardHandler.get_card(card_id)
        CoreHandler().check_permissions(
            request.user,
            DeleteCardOperationType.type,
            workspace=card.pipe.workspace,
            context=card,
        )
        CardHandler.delete_card(user=request.user, card=card)
        return Response(status=204)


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

        card = CardHandler.get_card(card_id)
        CoreHandler().check_permissions(
            request.user,
            MoveCardOperationType.type,
            workspace=card.pipe.workspace,
            context=card,
        )

        try:
            card = CardService.transition_card(
                user=request.user, card_id=card_id, to_phase=to_phase
            )
        except PhaseRuleViolationError as e:
            # Return structured error body with per-field rule violation details so
            # the frontend can render a validation modal with the failed rule checklist.
            return Response(
                {
                    "error": ERROR_PHASE_RULE_VIOLATION[0],
                    "detail": ERROR_PHASE_RULE_VIOLATION[2],
                    "failed_rules": e.failed_rules,
                },
                status=ERROR_PHASE_RULE_VIOLATION[1],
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
        CoreHandler().check_permissions(
            request.user,
            ReadCardHistoryOperationType.type,
            workspace=card.pipe.workspace,
            context=card,
        )
        history = card.history.all()
        serializer = CardPhaseHistorySerializer(history, many=True)
        return Response(serializer.data)


class CardCommentListView(APIView):
    """Lists and creates comments for a card."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="card_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the card to list comments for.",
            )
        ],
        tags=["Pipe cards"],
        operation_id="list_pipe_card_comments",
        description=(
            "Returns all non-trashed top-level comments for the card, with their "
            "direct replies nested one level deep."
        ),
        responses={
            200: CardCommentSerializer(many=True),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_CARD_NOT_FOUND"]),
        },
    )
    @map_exceptions({CardNotFoundError: ERROR_CARD_NOT_FOUND})
    def get(self, request, card_id: int):
        """List top-level comments for a card with replies."""

        card = CardHandler.get_card(card_id)
        CoreHandler().check_permissions(
            request.user,
            ListCardCommentsOperationType.type,
            workspace=card.pipe.workspace,
            context=card,
        )
        comments = CardCommentHandler.list_comments(card=card)
        serializer = CardCommentSerializer(comments, many=True)
        return Response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="card_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the card to comment on.",
            )
        ],
        tags=["Pipe cards"],
        operation_id="create_pipe_card_comment",
        description=(
            "Creates a new comment on a card. Optionally pass parent_id to create a "
            "reply to an existing top-level comment (one level of threading only)."
        ),
        request=CreateCommentSerializer,
        responses={
            200: CardCommentSerializer,
            400: get_error_schema(["ERROR_NESTED_REPLY_NOT_ALLOWED", "ERROR_REQUEST_BODY_VALIDATION"]),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_CARD_NOT_FOUND", "ERROR_COMMENT_NOT_FOUND"]),
        },
    )
    @map_exceptions(
        {
            CardNotFoundError: ERROR_CARD_NOT_FOUND,
            CommentNotFoundError: ERROR_COMMENT_NOT_FOUND,
            NestedReplyNotAllowedError: ERROR_NESTED_REPLY_NOT_ALLOWED,
        }
    )
    @validate_body(CreateCommentSerializer)
    def post(self, request, data: dict, card_id: int):
        """Create a comment (or reply) on a card."""

        card = CardHandler.get_card(card_id)
        CoreHandler().check_permissions(
            request.user,
            CreateCardCommentOperationType.type,
            workspace=card.pipe.workspace,
            context=card,
        )
        parent = None
        parent_id = data.get("parent_id")
        if parent_id:
            try:
                parent = CardComment.objects.get(pk=parent_id, card=card, trashed=False)
            except CardComment.DoesNotExist:
                raise CommentNotFoundError(
                    f"Comment with id {parent_id} does not exist on this card."
                )

        comment = CardCommentHandler.create_comment(
            user=request.user,
            card=card,
            message=data["message"],
            parent=parent,
        )
        serializer = CardCommentSerializer(comment)
        return Response(serializer.data)
