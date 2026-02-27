from rest_framework import serializers

from baserow.contrib.pipe.models import Card


class KanbanCardSerializer(serializers.ModelSerializer):
    """
    Serializer for card objects in the kanban board view.

    Includes comment_count (annotated) and sla_status.
    sla_status is read via SerializerMethodField so it handles gracefully
    if the field is absent (pre-Phase-3 state).
    """

    comment_count = serializers.IntegerField(read_only=True, default=0)
    sla_status = serializers.SerializerMethodField()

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
            "comment_count",
            "sla_status",
        ]
        read_only_fields = fields

    def get_sla_status(self, obj):
        """Return sla_status if the field exists, else None (graceful degradation)."""
        return getattr(obj, "sla_status", None)


class KanbanColumnSerializer(serializers.Serializer):
    """
    Serializer for a single kanban column (one phase with its cards and counts).
    """

    id = serializers.IntegerField()
    name = serializers.CharField()
    order = serializers.IntegerField()
    is_done_phase = serializers.BooleanField()
    has_rules = serializers.BooleanField(default=False)
    count = serializers.IntegerField()
    late_count = serializers.IntegerField(default=0)
    expired_count = serializers.IntegerField(default=0)
    results = KanbanCardSerializer(many=True)


class KanbanBoardSerializer(serializers.Serializer):
    """
    Wrapper serializer for the full kanban board response.

    Takes a dict keyed by phase ID string; each value is a column data dict.
    Returns the same structure with each column serialized via KanbanColumnSerializer.
    """

    def to_representation(self, instance):
        """
        instance is a dict: {str(phase_id): column_data_dict}
        Returns a dict with each column serialized.
        """
        result = {}
        for phase_id_str, column_data in instance.items():
            result[phase_id_str] = KanbanColumnSerializer(column_data).data
        return result
