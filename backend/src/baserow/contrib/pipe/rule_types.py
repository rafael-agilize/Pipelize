from baserow.contrib.pipe.registries import PhaseRuleType


class RequiredFieldRuleType(PhaseRuleType):
    """
    A rule type that enforces a card field must be non-empty before the card
    can exit the phase. Supports direction filtering (forward-only or any direction).
    """

    type = "required_field"

    @property
    def model_class(self):
        from baserow.contrib.pipe.models import RequiredFieldRule

        return RequiredFieldRule

    allowed_fields = ["is_active", "type", "field_id", "direction"]
    serializer_field_names = ["is_active", "type", "field_id", "direction"]
    request_serializer_field_names = ["is_active", "type", "field_id", "direction"]

    def validate_exit(self, card, rule) -> bool:
        """
        Returns False if the card's field value is empty (None, "", [], or {}).
        """

        value = card.data.get(str(rule.field_id))
        if value is None or value == "" or value == [] or value == {}:
            return False
        return True

    def get_error_payload(self, card, rule) -> dict:
        """
        Returns structured error payload for a failed required-field rule.
        """

        field_name = self._get_field_name(rule.field_id)
        return {
            "field_id": rule.field_id,
            "field_name": field_name,
            "message": f"Field '{field_name}' is required before moving to the next phase.",
            "rule_type": self.type,
        }

    def _get_field_name(self, field_id: int) -> str:
        """
        Looks up the field name from the database. Falls back to 'field_{field_id}'
        if the field no longer exists.
        """

        try:
            from baserow.contrib.database.fields.models import Field

            return Field.objects.values_list("name", flat=True).get(pk=field_id)
        except Exception:
            return f"field_{field_id}"
