from rest_framework import serializers

from baserow.contrib.pipe.models import Phase


class PhaseSerializer(serializers.ModelSerializer):
    """Serializer for reading Phase instances."""

    pipe_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Phase
        fields = [
            "id",
            "pipe_id",
            "name",
            "order",
            "is_done_phase",
            "field_visibility",
            "created_on",
            "updated_on",
        ]
        read_only_fields = [
            "id",
            "pipe_id",
            "order",
            "created_on",
            "updated_on",
        ]


class CreatePhaseSerializer(serializers.Serializer):
    """Serializer for creating a new Phase."""

    name = serializers.CharField(max_length=255, required=True)


class UpdatePhaseSerializer(serializers.Serializer):
    """Serializer for updating an existing Phase."""

    name = serializers.CharField(max_length=255, required=False)
    is_done_phase = serializers.BooleanField(required=False)
    field_visibility = serializers.DictField(
        child=serializers.BooleanField(),
        required=False,
    )


class OrderPhasesSerializer(serializers.Serializer):
    """Serializer for reordering phases."""

    phase_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True,
    )
