"""
Serializers for SLA configuration and card SLA status fields.

WorkCalendarSerializer and SLAPolicySerializer handle GET/PUT of pipe SLA settings.
CardSLAStatusSerializer provides read-only SLA indicator data for card detail view.
"""
from rest_framework import serializers

from baserow.contrib.pipe.models import SLAPolicy, WorkCalendar


class WorkCalendarSerializer(serializers.ModelSerializer):
    """Serialize the work calendar configuration for a pipe."""

    class Meta:
        model = WorkCalendar
        fields = [
            "id",
            "timezone",
            "work_start",
            "work_end",
            "working_days",
            "state_subdiv",
            "custom_holidays",
        ]


class SLAPolicySerializer(serializers.ModelSerializer):
    """Serialize the SLA policy (time limits) for a pipe."""

    class Meta:
        model = SLAPolicy
        fields = ["id", "phase_limit_hours", "pipe_limit_hours"]


class CardSLAStatusSerializer(serializers.Serializer):
    """
    Read-only serializer for card SLA status fields.

    Provides computed fields used by the card detail view to display
    SLA indicators. SLA status appears in card detail ONLY — not in
    board/kanban views (per CONTEXT.md: "board view stays clean").
    """

    sla_status = serializers.CharField(read_only=True)
    sla_phase_deadline = serializers.DateTimeField(read_only=True, allow_null=True)
    sla_pipe_deadline = serializers.DateTimeField(read_only=True, allow_null=True)
    sla_time_remaining_seconds = serializers.SerializerMethodField()
    sla_indicator_color = serializers.SerializerMethodField()

    def get_sla_time_remaining_seconds(self, obj):
        """
        Compute seconds remaining until the most relevant deadline.

        Uses phase deadline if available, falls back to pipe deadline.
        Returns a negative integer when the deadline is overdue.
        Returns None if no deadline is set.
        """
        from django.utils import timezone

        now = timezone.now()

        # Phase deadline takes priority for "time remaining" display
        deadline = obj.sla_phase_deadline or obj.sla_pipe_deadline
        if not deadline:
            return None
        diff = (deadline - now).total_seconds()
        return int(diff)  # Negative = overdue

    def get_sla_indicator_color(self, obj):
        """
        Return the color code for the SLA indicator.

        Colors: green (on_time), yellow (late), red (expired).
        Defaults to green for unknown statuses.
        """
        status = getattr(obj, "sla_status", "on_time")
        return {
            "on_time": "green",
            "late": "yellow",
            "expired": "red",
        }.get(status, "green")
