from abc import abstractmethod

from baserow.core.registry import (
    CustomFieldsInstanceMixin,
    CustomFieldsRegistryMixin,
    Instance,
    ModelInstanceMixin,
    ModelRegistryMixin,
    Registry,
)


class PhaseRuleType(ModelInstanceMixin, CustomFieldsInstanceMixin, Instance):
    """
    Abstract base class for phase rule types.

    A subclass defines a specific rule behavior for phase transitions.
    Rules can enforce required fields, regex patterns, conditional logic, etc.
    """

    allowed_fields = ["is_active", "type"]
    serializer_field_names = ["is_active", "type"]
    request_serializer_field_names = ["is_active", "type"]

    @abstractmethod
    def validate_exit(self, card, rule) -> bool:
        """
        Checks whether the card satisfies this rule for exiting the phase.

        :param card: The Card instance being validated.
        :param rule: The concrete rule instance (e.g. RequiredFieldRule).
        :return: True if the card satisfies the rule, False otherwise.
        """

        raise NotImplementedError()

    @abstractmethod
    def get_error_payload(self, card, rule) -> dict:
        """
        Returns a structured error payload describing why the rule failed.

        :param card: The Card instance that failed validation.
        :param rule: The concrete rule instance.
        :return: Dict with field_id, field_name, message, rule_type keys.
        """

        raise NotImplementedError()


class PhaseRuleTypeRegistry(ModelRegistryMixin, CustomFieldsRegistryMixin, Registry):
    name = "phase_rule"


phase_rule_type_registry = PhaseRuleTypeRegistry()
