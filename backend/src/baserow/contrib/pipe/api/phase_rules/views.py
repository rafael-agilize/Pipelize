from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.status import HTTP_201_CREATED, HTTP_204_NO_CONTENT
from rest_framework.views import APIView

from baserow.api.decorators import map_exceptions, validate_body
from baserow.api.schemas import get_error_schema
from baserow.contrib.pipe.exceptions import PhaseNotFoundError, PhaseRuleNotFoundError
from baserow.contrib.pipe.handler import PhaseHandler, PhaseRuleHandler
from baserow.contrib.pipe.operations import (
    ReadPhaseOperationType,
    UpdatePhaseOperationType,
)
from baserow.core.handler import CoreHandler

from .errors import ERROR_PHASE_RULE_NOT_FOUND
from .serializers import (
    CreatePhaseRuleSerializer,
    UpdatePhaseRuleSerializer,
    serialize_phase_rule,
    serialize_phase_rules,
)


class PhaseRuleListView(APIView):
    """Lists phase rules and creates new rules for a phase."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="phase_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the phase to list rules for.",
            )
        ],
        tags=["Pipe phase rules"],
        operation_id="list_phase_rules",
        description=(
            "Lists all active phase rules for the phase with the given phase_id."
        ),
        responses={
            200: None,
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PHASE_NOT_FOUND"]),
        },
    )
    @map_exceptions({PhaseNotFoundError: ("ERROR_PHASE_NOT_FOUND", 404, "Phase not found.")})
    def get(self, request, phase_id: int):
        """List all active rules for the given phase."""

        phase = PhaseHandler.get_phase(phase_id)
        CoreHandler().check_permissions(
            request.user,
            ReadPhaseOperationType.type,
            workspace=phase.pipe.workspace,
            context=phase,
        )

        rules = PhaseRuleHandler.get_active_rules_for_phase(phase)
        return Response(serialize_phase_rules(rules))

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="phase_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the phase to create a rule for.",
            )
        ],
        tags=["Pipe phase rules"],
        operation_id="create_phase_rule",
        description="Creates a new phase rule for the phase with the given phase_id.",
        request=CreatePhaseRuleSerializer,
        responses={
            201: None,
            400: get_error_schema(["ERROR_REQUEST_BODY_VALIDATION"]),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PHASE_NOT_FOUND"]),
        },
    )
    @map_exceptions({PhaseNotFoundError: ("ERROR_PHASE_NOT_FOUND", 404, "Phase not found.")})
    @validate_body(CreatePhaseRuleSerializer)
    def post(self, request, data: dict, phase_id: int):
        """Create a new rule for the given phase."""

        phase = PhaseHandler.get_phase(phase_id)
        CoreHandler().check_permissions(
            request.user,
            UpdatePhaseOperationType.type,
            workspace=phase.pipe.workspace,
            context=phase,
        )

        rule_type_name = data.pop("type")
        rule = PhaseRuleHandler.create_rule(
            user=request.user,
            phase=phase,
            rule_type_name=rule_type_name,
            data=data,
        )
        return Response(serialize_phase_rule(rule), status=HTTP_201_CREATED)


class PhaseRuleView(APIView):
    """Retrieves, updates, and deletes a single phase rule."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="phase_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the phase.",
            ),
            OpenApiParameter(
                name="rule_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the rule to retrieve.",
            ),
        ],
        tags=["Pipe phase rules"],
        operation_id="get_phase_rule",
        description="Retrieves a single phase rule by ID.",
        responses={
            200: None,
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PHASE_RULE_NOT_FOUND"]),
        },
    )
    @map_exceptions({PhaseRuleNotFoundError: ERROR_PHASE_RULE_NOT_FOUND})
    def get(self, request, phase_id: int, rule_id: int):
        """Retrieve a single phase rule by ID."""

        rule = PhaseRuleHandler.get_rule(rule_id)
        CoreHandler().check_permissions(
            request.user,
            ReadPhaseOperationType.type,
            workspace=rule.phase.pipe.workspace,
            context=rule.phase,
        )
        return Response(serialize_phase_rule(rule))

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="phase_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the phase.",
            ),
            OpenApiParameter(
                name="rule_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the rule to update.",
            ),
        ],
        tags=["Pipe phase rules"],
        operation_id="update_phase_rule",
        description=(
            "Updates a phase rule. Supports toggling is_active, changing direction, "
            "and updating field_id."
        ),
        request=UpdatePhaseRuleSerializer,
        responses={
            200: None,
            400: get_error_schema(["ERROR_REQUEST_BODY_VALIDATION"]),
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PHASE_RULE_NOT_FOUND"]),
        },
    )
    @map_exceptions({PhaseRuleNotFoundError: ERROR_PHASE_RULE_NOT_FOUND})
    @validate_body(UpdatePhaseRuleSerializer)
    def patch(self, request, data: dict, phase_id: int, rule_id: int):
        """Update a phase rule."""

        rule = PhaseRuleHandler.get_rule(rule_id)
        CoreHandler().check_permissions(
            request.user,
            UpdatePhaseOperationType.type,
            workspace=rule.phase.pipe.workspace,
            context=rule.phase,
        )
        rule = PhaseRuleHandler.update_rule(user=request.user, rule=rule, data=data)
        return Response(serialize_phase_rule(rule))

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="phase_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the phase.",
            ),
            OpenApiParameter(
                name="rule_id",
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.INT,
                description="The ID of the rule to delete.",
            ),
        ],
        tags=["Pipe phase rules"],
        operation_id="delete_phase_rule",
        description="Deletes a phase rule.",
        responses={
            204: None,
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PHASE_RULE_NOT_FOUND"]),
        },
    )
    @map_exceptions({PhaseRuleNotFoundError: ERROR_PHASE_RULE_NOT_FOUND})
    def delete(self, request, phase_id: int, rule_id: int):
        """Delete a phase rule."""

        rule = PhaseRuleHandler.get_rule(rule_id)
        CoreHandler().check_permissions(
            request.user,
            UpdatePhaseOperationType.type,
            workspace=rule.phase.pipe.workspace,
            context=rule.phase,
        )
        PhaseRuleHandler.delete_rule(user=request.user, rule=rule)
        return Response(status=HTTP_204_NO_CONTENT)
