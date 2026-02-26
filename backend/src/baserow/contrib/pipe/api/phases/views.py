from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.status import HTTP_204_NO_CONTENT
from rest_framework.views import APIView

from baserow.api.decorators import map_exceptions, validate_body
from baserow.api.schemas import get_error_schema
from baserow.contrib.pipe.exceptions import PhaseNotEmptyError, PhaseNotFoundError
from baserow.contrib.pipe.handler import PhaseHandler
from baserow.contrib.pipe.models import Pipe
from baserow.contrib.pipe.operations import (
    CreatePhaseOperationType,
    DeletePhaseOperationType,
    ListPhasesOperationType,
    ReadPhaseOperationType,
    ReorderPhasesOperationType,
    UpdatePhaseOperationType,
)
from baserow.core.handler import CoreHandler

from .errors import ERROR_PHASE_NOT_EMPTY, ERROR_PHASE_NOT_FOUND
from .serializers import (
    CreatePhaseSerializer,
    OrderPhasesSerializer,
    PhaseSerializer,
    UpdatePhaseSerializer,
)


class PhaseListView(APIView):
    """Lists phases for a pipe and creates new phases."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="pipe_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the pipe to list phases for.",
            )
        ],
        tags=["Pipe phases"],
        operation_id="list_pipe_phases",
        description=(
            "Lists all phases of the pipe related to the provided pipe_id in order."
        ),
        responses={
            200: PhaseSerializer(many=True),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PIPE_DOES_NOT_EXIST"]),
        },
    )
    def get(self, request, pipe_id: int):
        """List all phases for the given pipe."""

        try:
            pipe = Pipe.objects.select_related("workspace").get(pk=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=404,
            )

        CoreHandler().check_permissions(
            request.user,
            ListPhasesOperationType.type,
            workspace=pipe.workspace,
            context=pipe,
        )

        phases = pipe.phases.all()
        serializer = PhaseSerializer(phases, many=True)
        return Response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="pipe_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the pipe to create a phase in.",
            )
        ],
        tags=["Pipe phases"],
        operation_id="create_pipe_phase",
        description="Creates a new phase in the pipe with the given pipe_id.",
        request=CreatePhaseSerializer,
        responses={
            200: PhaseSerializer,
            400: get_error_schema(["ERROR_REQUEST_BODY_VALIDATION"]),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PIPE_DOES_NOT_EXIST"]),
        },
    )
    @validate_body(CreatePhaseSerializer)
    def post(self, request, data: dict, pipe_id: int):
        """Create a new phase in the given pipe."""

        try:
            pipe = Pipe.objects.select_related("workspace").get(pk=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=404,
            )

        CoreHandler().check_permissions(
            request.user,
            CreatePhaseOperationType.type,
            workspace=pipe.workspace,
            context=pipe,
        )

        phase = PhaseHandler.create_phase(user=request.user, pipe=pipe, name=data["name"])
        serializer = PhaseSerializer(phase)
        return Response(serializer.data)


class PhaseView(APIView):
    """Retrieves, updates, and deletes a single phase."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="phase_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the phase to retrieve.",
            )
        ],
        tags=["Pipe phases"],
        operation_id="get_pipe_phase",
        description="Retrieves the phase with the given phase_id.",
        responses={
            200: PhaseSerializer,
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PHASE_NOT_FOUND"]),
        },
    )
    @map_exceptions({PhaseNotFoundError: ERROR_PHASE_NOT_FOUND})
    def get(self, request, phase_id: int):
        """Retrieve a single phase by ID."""

        phase = PhaseHandler.get_phase(phase_id)
        CoreHandler().check_permissions(
            request.user,
            ReadPhaseOperationType.type,
            workspace=phase.pipe.workspace,
            context=phase,
        )
        serializer = PhaseSerializer(phase)
        return Response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="phase_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the phase to update.",
            )
        ],
        tags=["Pipe phases"],
        operation_id="update_pipe_phase",
        description=(
            "Updates the phase with the given phase_id. Only provided fields are updated. "
            "If is_done_phase is set to True, any previous done phase in the same pipe is unset."
        ),
        request=UpdatePhaseSerializer,
        responses={
            200: PhaseSerializer,
            400: get_error_schema(["ERROR_REQUEST_BODY_VALIDATION"]),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PHASE_NOT_FOUND"]),
        },
    )
    @map_exceptions({PhaseNotFoundError: ERROR_PHASE_NOT_FOUND})
    def patch(self, request, phase_id: int):
        """Update a single phase by ID."""

        phase = PhaseHandler.get_phase(phase_id)
        CoreHandler().check_permissions(
            request.user,
            UpdatePhaseOperationType.type,
            workspace=phase.pipe.workspace,
            context=phase,
        )

        # Pass phase in serializer context so UpdatePhaseSerializer can validate
        # the hidden+required contradiction (field_visibility cross-validation).
        serializer = UpdatePhaseSerializer(
            data=request.data, context={"phase": phase}
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        phase = PhaseHandler.update_phase(
            user=request.user,
            phase=phase,
            name=data.get("name"),
            is_done_phase=data.get("is_done_phase"),
            field_visibility=data.get("field_visibility"),
        )
        serializer = PhaseSerializer(phase)
        return Response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="phase_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the phase to delete.",
            )
        ],
        tags=["Pipe phases"],
        operation_id="delete_pipe_phase",
        description=(
            "Deletes the phase with the given phase_id. "
            "The phase cannot be deleted if it still contains cards."
        ),
        responses={
            204: None,
            400: get_error_schema(["ERROR_PHASE_NOT_EMPTY"]),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PHASE_NOT_FOUND"]),
        },
    )
    @map_exceptions(
        {
            PhaseNotFoundError: ERROR_PHASE_NOT_FOUND,
            PhaseNotEmptyError: ERROR_PHASE_NOT_EMPTY,
        }
    )
    def delete(self, request, phase_id: int):
        """Delete a single phase by ID."""

        phase = PhaseHandler.get_phase(phase_id)
        CoreHandler().check_permissions(
            request.user,
            DeletePhaseOperationType.type,
            workspace=phase.pipe.workspace,
            context=phase,
        )
        PhaseHandler.delete_phase(user=request.user, phase=phase)
        return Response(status=HTTP_204_NO_CONTENT)


class PhasesOrderView(APIView):
    """Reorders phases within a pipe."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="pipe_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the pipe whose phases are being reordered.",
            )
        ],
        tags=["Pipe phases"],
        operation_id="order_pipe_phases",
        description=(
            "Reorders the phases within a pipe according to the provided phase_ids list."
        ),
        request=OrderPhasesSerializer,
        responses={
            200: OrderPhasesSerializer,
            400: get_error_schema(["ERROR_REQUEST_BODY_VALIDATION"]),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PIPE_DOES_NOT_EXIST"]),
        },
    )
    @validate_body(OrderPhasesSerializer)
    def post(self, request, data: dict, pipe_id: int):
        """Reorder phases in the given pipe."""

        try:
            pipe = Pipe.objects.select_related("workspace").get(pk=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=404,
            )

        CoreHandler().check_permissions(
            request.user,
            ReorderPhasesOperationType.type,
            workspace=pipe.workspace,
            context=pipe,
        )

        new_order = PhaseHandler.reorder_phases(
            user=request.user, pipe=pipe, new_order=data["phase_ids"]
        )
        return Response({"phase_ids": new_order})
