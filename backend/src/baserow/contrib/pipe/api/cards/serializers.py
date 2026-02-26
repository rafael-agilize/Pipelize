from django.utils import timezone
from rest_framework import serializers

from baserow.contrib.pipe.models import Card, CardComment, CardPhaseHistory

# SLA indicator color mapping (per CONTEXT.md: three colors for three statuses)
_SLA_INDICATOR_COLORS = {
    "on_time": "green",
    "late": "yellow",
    "expired": "red",
}


class CardSerializer(serializers.ModelSerializer):
    """
    Serializer for full card detail responses.

    Includes SLA status fields (sla_status, sla_phase_deadline, sla_pipe_deadline,
    sla_time_remaining_seconds, sla_indicator_color) for card detail view.
    SLA fields are intentionally NOT included in board/kanban list views to keep
    the board view clean (per CONTEXT.md decision).
    """

    sla_time_remaining_seconds = serializers.SerializerMethodField(read_only=True)
    sla_indicator_color = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Card
        fields = [
            "id",
            "card_number",
            "pipe_id",
            "current_phase_id",
            "data",
            "created_by_id",
            "created_on",
            "updated_on",
            "order",
            # SLA status fields (card detail only)
            "sla_status",
            "sla_phase_deadline",
            "sla_pipe_deadline",
            "sla_time_remaining_seconds",
            "sla_indicator_color",
        ]
        read_only_fields = [
            "id",
            "card_number",
            "pipe_id",
            "current_phase_id",
            "created_by_id",
            "created_on",
            "updated_on",
            "sla_status",
            "sla_phase_deadline",
            "sla_pipe_deadline",
            "sla_time_remaining_seconds",
            "sla_indicator_color",
        ]

    def get_sla_time_remaining_seconds(self, obj):
        """
        Compute seconds remaining until the most relevant deadline.

        Phase deadline is used when available; falls back to pipe deadline.
        Returns a negative integer when overdue. Returns None if no deadline.
        """
        now = timezone.now()
        deadline = obj.sla_phase_deadline or obj.sla_pipe_deadline
        if not deadline:
            return None
        return int((deadline - now).total_seconds())

    def get_sla_indicator_color(self, obj):
        """Return color code: green (on_time), yellow (late), red (expired)."""
        return _SLA_INDICATOR_COLORS.get(obj.sla_status, "green")


class CreateCardSerializer(serializers.Serializer):
    """Serializer for card creation requests."""

    phase_id = serializers.IntegerField(required=True)
    data = serializers.DictField(required=False, default=dict)


class UpdateCardSerializer(serializers.Serializer):
    """Serializer for partial card field updates (data merge)."""

    data = serializers.DictField(required=True)


class MoveCardSerializer(serializers.Serializer):
    """Serializer for moving a card to a different phase."""

    to_phase_id = serializers.IntegerField(required=True)


class CardPhaseHistorySerializer(serializers.ModelSerializer):
    """Serializer for card audit trail entries."""

    class Meta:
        model = CardPhaseHistory
        fields = [
            "id",
            "event_type",
            "timestamp",
            "user_id",
            "user_name",
            "metadata",
        ]
        read_only_fields = fields


class CardCommentReplySerializer(serializers.ModelSerializer):
    """Serializer for reply comments (depth=1 — no nested replies in output)."""

    user_name = serializers.SerializerMethodField()

    class Meta:
        model = CardComment
        fields = [
            "id",
            "card_id",
            "user_id",
            "user_name",
            "message",
            "parent_id",
            "created_on",
            "updated_on",
        ]
        read_only_fields = fields

    def get_user_name(self, obj):
        return obj.user.first_name if obj.user else ""


class CardCommentSerializer(serializers.ModelSerializer):
    """Serializer for top-level card comments with replies nested one level deep."""

    user_name = serializers.SerializerMethodField()
    replies = CardCommentReplySerializer(many=True, read_only=True)

    class Meta:
        model = CardComment
        fields = [
            "id",
            "card_id",
            "user_id",
            "user_name",
            "message",
            "parent_id",
            "created_on",
            "updated_on",
            "replies",
        ]
        read_only_fields = fields

    def get_user_name(self, obj):
        return obj.user.first_name if obj.user else ""


class CreateCommentSerializer(serializers.Serializer):
    """Serializer for comment creation requests."""

    message = serializers.JSONField(required=True)
    parent_id = serializers.IntegerField(required=False, allow_null=True, default=None)
