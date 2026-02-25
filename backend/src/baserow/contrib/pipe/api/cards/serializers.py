from rest_framework import serializers

from baserow.contrib.pipe.models import Card, CardPhaseHistory


class CardSerializer(serializers.ModelSerializer):
    """Serializer for full card detail responses."""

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
        ]
        read_only_fields = [
            "id",
            "card_number",
            "pipe_id",
            "current_phase_id",
            "created_by_id",
            "created_on",
            "updated_on",
        ]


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
