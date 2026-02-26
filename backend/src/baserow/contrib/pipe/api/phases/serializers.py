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
        help_text=(
            "Map of field_id (str) to visibility bool. True=visible, False=hidden. "
            "Absent key = visible by default."
        ),
    )

    def validate(self, data):
        """
        Guards against the hidden+required contradiction: a field cannot be hidden
        (field_visibility[field_id]=False) while also having an active RequiredFieldRule.

        This enforces the locked decision: "A hidden field cannot be marked as required
        — the 'Required' toggle is disabled/grayed out when 'Visible' is off."

        The phase instance must be provided via serializer context under the key 'phase'
        for this validation to run. When no phase is in context, the check is skipped.
        """

        field_visibility = data.get("field_visibility")
        if not field_visibility:
            return data

        # Collect field IDs that are explicitly hidden
        hidden_field_ids = {
            int(field_id)
            for field_id, visible in field_visibility.items()
            if not visible
        }

        if not hidden_field_ids:
            return data

        phase = self.context.get("phase")
        if phase is None:
            return data

        # Check for active RequiredFieldRules on hidden fields
        from baserow.contrib.pipe.models import RequiredFieldRule

        conflicts = RequiredFieldRule.objects.filter(
            phase=phase,
            is_active=True,
            field_id__in=hidden_field_ids,
        ).values_list("field_id", flat=True)

        if conflicts:
            # Build a human-readable message listing all conflicting field IDs
            conflict_ids = ", ".join(str(fid) for fid in conflicts)
            raise serializers.ValidationError(
                {
                    "field_visibility": (
                        f"Field(s) with id(s) [{conflict_ids}] cannot be hidden because "
                        f"they have active required rules. Remove the required rules first."
                    )
                }
            )

        return data


class OrderPhasesSerializer(serializers.Serializer):
    """Serializer for reordering phases."""

    phase_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True,
    )
