"""
SLA settings REST API views for pipe administration.

Provides GET/PUT endpoints for WorkCalendar and SLAPolicy per pipe.
When SLAPolicy is updated, triggers an immediate sla_check_task.delay()
recalculation so the new limits take effect without waiting for the next
scheduled run (Pitfall 4 from CONTEXT.md).

SLA status fields are available on card detail only — not on kanban/board
list views — to keep the board view clean (per CONTEXT.md decision).
"""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from baserow.contrib.pipe.models import Pipe, SLAPolicy, WorkCalendar
from baserow.contrib.pipe.tasks import sla_check_task

from .serializers import SLAPolicySerializer, WorkCalendarSerializer


class WorkCalendarView(APIView):
    """
    GET/PUT the work calendar configuration for a pipe.

    GET: Returns the current work calendar settings (timezone, hours, days).
    PUT: Updates the work calendar (partial update supported).
    Returns 404 if the pipe does not have a work calendar configured.
    """

    permission_classes = (IsAuthenticated,)

    def get(self, request, pipe_id: int):
        """Return the work calendar for the given pipe."""
        try:
            pipe = Pipe.objects.get(id=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            calendar = pipe.work_calendar
        except WorkCalendar.DoesNotExist:
            return Response(
                {"error": "ERROR_WORK_CALENDAR_NOT_FOUND",
                 "detail": "This pipe does not have a work calendar configured."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(WorkCalendarSerializer(calendar).data)

    def put(self, request, pipe_id: int):
        """Update (or create) the work calendar for the given pipe."""
        try:
            pipe = Pipe.objects.get(id=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )

        calendar, created = WorkCalendar.objects.get_or_create(pipe=pipe)
        serializer = WorkCalendarSerializer(calendar, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class SLAPolicyView(APIView):
    """
    GET/PUT the SLA policy (time limits) for a pipe.

    GET: Returns phase_limit_hours and pipe_limit_hours.
    PUT: Updates policy and immediately triggers sla_check_task.delay() so the
         new limits are applied without waiting for the next scheduled sweep
         (Pitfall 4: admin changing SLA limits must trigger immediate recalculation).
    Returns 404 if the pipe does not have an SLA policy configured.
    """

    permission_classes = (IsAuthenticated,)

    def get(self, request, pipe_id: int):
        """Return the SLA policy for the given pipe."""
        try:
            pipe = Pipe.objects.get(id=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            policy = pipe.sla_policy
        except SLAPolicy.DoesNotExist:
            return Response(
                {"error": "ERROR_SLA_POLICY_NOT_FOUND",
                 "detail": "This pipe does not have an SLA policy configured."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(SLAPolicySerializer(policy).data)

    def put(self, request, pipe_id: int):
        """Update (or create) the SLA policy for the given pipe."""
        try:
            pipe = Pipe.objects.get(id=pipe_id)
        except Pipe.DoesNotExist:
            return Response(
                {"error": "ERROR_PIPE_DOES_NOT_EXIST", "detail": "The pipe does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )

        policy, created = SLAPolicy.objects.get_or_create(pipe=pipe)
        serializer = SLAPolicySerializer(policy, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        # CRITICAL: Trigger immediate SLA recalculation when admin changes limits.
        # Without this, new limits only take effect on the next scheduled sweep
        # (up to 1 minute delay). This ensures immediate consistency. (Pitfall 4)
        sla_check_task.delay()

        return Response(serializer.data)
