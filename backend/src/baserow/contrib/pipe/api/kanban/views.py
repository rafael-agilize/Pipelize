from django.core.exceptions import FieldDoesNotExist

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from baserow.api.schemas import get_error_schema
from baserow.contrib.pipe.models import Card, PhaseRule, Pipe
from baserow.contrib.pipe.operations import ListPhasesOperationType
from baserow.core.exceptions import UserNotInWorkspace
from baserow.core.handler import CoreHandler

from baserow.contrib.pipe.api.fields.serializers import PipeFieldSerializer

from .serializers import KanbanBoardSerializer, KanbanColumnSerializer


def _sla_field_exists():
    """Check if Card.sla_status field exists (Phase 3 may not have run yet)."""
    try:
        Card._meta.get_field("sla_status")
        return True
    except FieldDoesNotExist:
        return False


class PipeKanbanBoardView(APIView):
    """
    Returns the full kanban board state for a pipe: all phases with their
    first N cards grouped by phase, plus SLA summary counts per phase.

    Supports per-phase pagination via offset/limit query params, plus
    filter__field_* and order_by query params (same semantics as CardListView).
    """

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["Pipe kanban"],
        operation_id="get_pipe_kanban_board",
        description=(
            "Returns all phases for the pipe with their paginated card lists and "
            "SLA summary counts (count, late_count, expired_count). Supports "
            "filter__field_* and order_by query parameters identical to CardListView."
        ),
        responses={
            200: KanbanBoardSerializer,
            401: get_error_schema(["ERROR_PERMISSION_DENIED"]),
            404: get_error_schema(["ERROR_PIPE_DOES_NOT_EXIST"]),
        },
    )
    def get(self, request, pipe_id: int):
        """Return the kanban board state for the given pipe."""

        try:
            pipe = Pipe.objects.select_related("workspace").get(pk=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {
                    "error": "ERROR_PIPE_DOES_NOT_EXIST",
                    "detail": "The pipe does not exist.",
                },
                status=404,
            )

        # Permission check at pipe level — kanban reads all phases and cards
        # Uses ListPhasesOperationType (pipe-scope) since we read across all phases
        try:
            CoreHandler().check_permissions(
                request.user,
                ListPhasesOperationType.type,
                workspace=pipe.workspace,
                context=pipe,
            )
        except UserNotInWorkspace:
            return Response(
                {
                    "error": "ERROR_USER_NOT_IN_GROUP",
                    "detail": "The user does not belong to this workspace.",
                },
                status=400,
            )

        # Parse pagination query params
        try:
            limit = min(int(request.GET.get("limit", 50)), 200)
        except (ValueError, TypeError):
            limit = 50
        try:
            offset = max(int(request.GET.get("offset", 0)), 0)
        except (ValueError, TypeError):
            offset = 0

        # Build base card queryset (all non-trashed cards for this pipe)
        from django.db.models import Count, Q

        # Fetch pipe fields EARLY — needed for search resolution and reused at bottom
        from baserow.contrib.pipe.handler import PipeFieldHandler

        pipe_fields = list(PipeFieldHandler.list_fields(pipe).order_by("order"))

        base_card_qs = Card.objects.filter(pipe=pipe, trashed=False)

        # Apply filter__field_* params (same logic as CardListView)
        for param, value in request.GET.items():
            if param.startswith("filter__"):
                json_path = param.replace("filter__", "data__", 1)
                if json_path.endswith("__isnull"):
                    value = value.lower() == "true"
                base_card_qs = base_card_qs.filter(**{json_path: value})

        # Apply search across all text-type fields (replaces broken data__title__icontains)
        # Card data uses numeric-string field IDs (e.g., "42") — never a literal "title" key.
        # Django JSONField treats purely-numeric path segments as array indices (data ->> 16),
        # but our JSON keys are strings ("16"), so we use RawSQL with parameterized queries
        # to emit the correct PostgreSQL syntax: data ->> '16' (string key lookup).
        search = request.GET.get("search", "").strip()
        if search:
            from django.db.models import CharField
            from django.db.models.expressions import RawSQL

            TEXT_FIELD_TYPES = ("text", "email", "url", "phone", "cpf", "cnpj")
            text_fields = [f for f in pipe_fields if f.field_type in TEXT_FIELD_TYPES]
            if text_fields:
                base_card_qs = base_card_qs.annotate(
                    **{
                        f"field_{f.id}_val": RawSQL(
                            "(data ->> %s)", [str(f.id)],
                            output_field=CharField(),
                        )
                        for f in text_fields
                    }
                )
                q = Q()
                for f in text_fields:
                    q |= Q(**{f"field_{f.id}_val__icontains": search})
                base_card_qs = base_card_qs.filter(q)
            else:
                # No text fields — search term present but nothing to search against
                # Return empty results: "non-matching cards hidden entirely"
                base_card_qs = base_card_qs.none()

        # Apply order_by (same validation as CardListView)
        sort_field = request.GET.get("order_by", "order")
        sort_key = sort_field.lstrip("-")
        allowed_system = ("card_number", "created_on", "updated_on", "order")
        if sort_key not in allowed_system and not sort_key.startswith("data__"):
            sort_field = "order"

        # Annotate comment counts
        base_card_qs = base_card_qs.annotate(
            comment_count=Count("comments", filter=Q(comments__trashed=False))
        )

        # SLA field availability check (graceful degradation if Phase 3 not run)
        has_sla = _sla_field_exists()

        # Fetch phases in order and build the board dict manually
        # (Django Prefetch with sliced querysets is not supported)
        phases = pipe.phases.order_by("order")
        result = {}
        for phase in phases:
            phase_qs = base_card_qs.filter(current_phase=phase)

            # Per-phase pagination
            phase_cards = list(phase_qs.order_by(sort_field)[offset : offset + limit])
            total = phase_qs.count()

            # SLA counts — only query if the field exists
            if has_sla:
                late = base_card_qs.filter(
                    current_phase=phase, sla_status="late"
                ).count()
                expired = base_card_qs.filter(
                    current_phase=phase, sla_status="expired"
                ).count()
            else:
                late = 0
                expired = 0

            active_rule_count = PhaseRule.objects.filter(
                phase=phase, is_active=True
            ).count()

            result[str(phase.id)] = {
                "id": phase.id,
                "name": phase.name,
                "order": phase.order,
                "is_done_phase": phase.is_done_phase,
                "has_rules": active_rule_count > 0,
                "count": total,
                "late_count": late,
                "expired_count": expired,
                "results": phase_cards,
            }

        serializer = KanbanBoardSerializer(result)
        response_data = serializer.data

        # Include pipe field definitions so frontend doesn't need an extra API call
        # pipe_fields was already fetched at the top of this view — reuse it
        response_data["fields"] = PipeFieldSerializer(pipe_fields, many=True).data

        return Response(response_data)
