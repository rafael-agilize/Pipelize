from rest_framework import serializers


class StartFormFieldOptionSerializer(serializers.Serializer):
    field_id = serializers.IntegerField()
    help_text = serializers.CharField(required=False, allow_blank=True, default="")


class StartFormSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    pipe_id = serializers.IntegerField(read_only=True)
    title = serializers.CharField(allow_blank=True, required=False)
    description = serializers.CharField(allow_blank=True, required=False)
    field_options = StartFormFieldOptionSerializer(many=True, required=False)
    public = serializers.BooleanField(required=False)
    token = serializers.CharField(read_only=True)


class StartFormUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(allow_blank=True, required=False)
    description = serializers.CharField(allow_blank=True, required=False)
    field_options = StartFormFieldOptionSerializer(many=True, required=False)
    public = serializers.BooleanField(required=False)


class StartFormSubmitSerializer(serializers.Serializer):
    """Accepts dynamic field values as a flat dict keyed by field_id string."""

    data = serializers.DictField(
        child=serializers.JSONField(), required=False, default=dict
    )
