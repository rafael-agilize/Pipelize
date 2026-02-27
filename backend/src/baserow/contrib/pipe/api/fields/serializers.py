from rest_framework import serializers

from baserow.contrib.pipe.models import PIPE_FIELD_TYPE_CHOICES, PipeField


class PipeFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = PipeField
        fields = ["id", "name", "field_type", "order", "required", "options", "pipe_id"]
        read_only_fields = ["id", "order", "pipe_id"]


class CreatePipeFieldSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    field_type = serializers.ChoiceField(choices=PIPE_FIELD_TYPE_CHOICES)
    required = serializers.BooleanField(default=False)
    options = serializers.JSONField(default=dict, required=False)


class UpdatePipeFieldSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    field_type = serializers.ChoiceField(choices=PIPE_FIELD_TYPE_CHOICES, required=False)
    required = serializers.BooleanField(required=False)
    options = serializers.JSONField(required=False)
