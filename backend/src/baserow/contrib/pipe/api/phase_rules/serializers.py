from rest_framework import serializers

from baserow.contrib.pipe.models import PhaseRule, RequiredFieldRule


class BasePhaseRuleSerializer(serializers.ModelSerializer):
    """Base serializer for PhaseRule instances. Includes common fields."""

    type = serializers.SerializerMethodField()

    class Meta:
        model = PhaseRule
        fields = ["id", "type", "is_active", "created_on", "updated_on"]
        read_only_fields = ["id", "created_on", "updated_on"]

    def get_type(self, obj):
        return obj.type


class RequiredFieldRuleSerializer(BasePhaseRuleSerializer):
    """Serializer for RequiredFieldRule instances."""

    class Meta(BasePhaseRuleSerializer.Meta):
        model = RequiredFieldRule
        fields = BasePhaseRuleSerializer.Meta.fields + ["field_id", "direction"]

    direction = serializers.ChoiceField(
        choices=RequiredFieldRule.DIRECTION_CHOICES,
        default=RequiredFieldRule.DIRECTION_FORWARD,
    )
    field_id = serializers.IntegerField()


def get_phase_rule_serializer(rule):
    """
    Returns the appropriate serializer instance for a concrete PhaseRule subtype.
    """

    if isinstance(rule, RequiredFieldRule):
        return RequiredFieldRuleSerializer(rule)
    # Fallback for unknown types
    return BasePhaseRuleSerializer(rule)


def serialize_phase_rule(rule):
    """
    Serializes a concrete PhaseRule subtype to a dict.
    """

    return get_phase_rule_serializer(rule).data


def serialize_phase_rules(rules):
    """
    Serializes a list of concrete PhaseRule subtypes.
    """

    return [serialize_phase_rule(rule) for rule in rules]


class CreatePhaseRuleSerializer(serializers.Serializer):
    """Serializer for creating a new phase rule (POST)."""

    type = serializers.CharField(
        required=True,
        help_text="The rule type identifier (e.g. 'required_field').",
    )
    field_id = serializers.IntegerField(
        required=False,
        help_text="For required_field rules: the pipe field ID that must be non-empty.",
    )
    direction = serializers.CharField(
        required=False,
        default="forward",
        help_text="Direction constraint: 'forward' or 'any'.",
    )
    is_active = serializers.BooleanField(
        required=False,
        default=True,
        help_text="Whether the rule is active.",
    )


class UpdatePhaseRuleSerializer(serializers.Serializer):
    """Serializer for updating a phase rule (PATCH). All fields optional."""

    is_active = serializers.BooleanField(required=False)
    direction = serializers.CharField(required=False)
    field_id = serializers.IntegerField(required=False)
