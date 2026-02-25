"""
Field types for the Pipe application type.

Implements CurrencyFieldType and AssigneeSelectFieldType.
"""
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import models

from rest_framework import serializers

from baserow.contrib.database.fields.registries import FieldType
from baserow.contrib.database.formula import (
    BaserowFormulaNumberType,
    BaserowFormulaTextType,
    BaserowFormulaType,
)

from .models import AssigneeSelectField, CurrencyField

# ---------------------------------------------------------------------------
# Currency formatting locale map (display/export only — not stored in DB)
# ---------------------------------------------------------------------------

CURRENCY_FORMAT = {
    "BRL": {"prefix": "R$\u00a0", "thousands": ".", "decimal": ","},
    "USD": {"prefix": "$", "thousands": ",", "decimal": "."},
    "EUR": {"prefix": "\u20ac", "thousands": ".", "decimal": ","},
}


def format_currency(value: Decimal, currency: str) -> str:
    """
    Format a Decimal value using locale-aware currency formatting.

    BRL: R$ 1.234,56
    USD: $1,234.56
    EUR: €1.234,56
    """
    if value is None:
        return ""

    fmt = CURRENCY_FORMAT.get(currency, CURRENCY_FORMAT["USD"])
    # Quantize to 2 decimal places
    value = value.quantize(Decimal("0.01"))
    abs_value = abs(value)

    # Format with two decimal places
    str_value = f"{abs_value:.2f}"
    integer_part, decimal_part = str_value.split(".")

    # Add thousands separator to integer part
    reversed_int = integer_part[::-1]
    chunks = [reversed_int[i : i + 3] for i in range(0, len(reversed_int), 3)]
    formatted_int = fmt["thousands"].join(chunks)[::-1]

    sign = "-" if value < 0 else ""
    return f"{sign}{fmt['prefix']}{formatted_int}{fmt['decimal']}{decimal_part}"


# ---------------------------------------------------------------------------
# CurrencyFieldType
# ---------------------------------------------------------------------------


class CurrencyFieldType(FieldType):
    """
    Field type for storing monetary values with locale-aware formatting.

    - Values stored as Decimal(20, 2) in the database
    - Currency is fixed per field (all cells share same currency code)
    - Supported: BRL, USD, EUR
    - Precision: always 2 decimal places
    - CRITICAL: always use Decimal(str(value)) — never Decimal(float) to avoid
      floating-point precision loss (Pitfall 3 from RESEARCH.md)
    """

    type = "currency"
    model_class = CurrencyField
    allowed_fields = ["currency"]
    serializer_field_names = ["currency"]
    serializer_field_overrides = {
        "currency": serializers.ChoiceField(
            choices=["BRL", "USD", "EUR"],
            required=False,
            default="USD",
        ),
    }

    def get_model_field(self, instance, **kwargs):
        return models.DecimalField(
            max_digits=20,
            decimal_places=2,
            null=True,
            blank=True,
            **kwargs,
        )

    def prepare_value_for_db(self, instance, value):
        """
        Convert incoming value to Decimal(20, 2).

        Rules:
        - None or "" → None
        - Any numeric value → Decimal(str(value)).quantize(Decimal("0.01"))
        - Non-parseable string → ValidationError

        CRITICAL: Use Decimal(str(value)) not Decimal(value) to avoid float
        precision loss (e.g. Decimal(0.1) == 0.10000000000000000555...).
        """
        if value is None or value == "":
            return None
        try:
            return Decimal(str(value)).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError, TypeError):
            raise ValidationError(
                f"Invalid currency value for field {instance.id}: "
                f"'{value}' cannot be converted to a decimal number.",
                code="invalid",
            )

    def get_serializer_field(self, instance, **kwargs):
        kwargs.setdefault("required", False)
        return serializers.DecimalField(
            max_digits=20,
            decimal_places=2,
            allow_null=True,
            **kwargs,
        )

    def get_export_value(self, value, field_object, rich_value=False):
        if value is None:
            return value if rich_value else ""

        instance = field_object["field"]
        currency = getattr(instance, "currency", "USD")
        return format_currency(value, currency)

    def to_baserow_formula_type(self, field) -> BaserowFormulaType:
        return BaserowFormulaNumberType(
            number_decimal_places=2,
            nullable=True,
        )

    def get_value_for_filter(self, row, field):
        value = getattr(row, field.db_column)
        if value is None:
            return None
        return str(value)


# ---------------------------------------------------------------------------
# AssigneeSelectFieldType
# ---------------------------------------------------------------------------


class AssigneeSelectFieldType(FieldType):
    """
    Field type for assigning a single workspace member to a row.

    - Stores user_id as an IntegerField in the dynamic table column
    - Workspace scope enforced in prepare_value_for_db: only members of the
      same workspace as instance.table.database.workspace are valid
    - Single assignee for Phase 1 (multiple assignees deferred to later phase)
    - Assignment notifications deferred to Phase 2 (requires CARD-07 activity
      infrastructure)

    Cross-workspace rejection (Pitfall 5 from RESEARCH.md):
    Traverse instance.table.database.workspace to scope the WorkspaceUser query.
    """

    type = "assignee_select"
    model_class = AssigneeSelectField
    allowed_fields = []
    serializer_field_names = []

    def get_model_field(self, instance, **kwargs):
        return models.IntegerField(
            null=True,
            blank=True,
            **kwargs,
        )

    def prepare_value_for_db(self, instance, value):
        """
        Validate that the user_id belongs to the workspace of this field's table.

        Returns the user_id integer if valid, None if value is None.
        Raises ValidationError if the user is not a member of the workspace.
        """
        if value is None:
            return None

        from baserow.core.models import WorkspaceUser

        workspace = instance.table.database.workspace
        is_member = WorkspaceUser.objects.filter(
            workspace=workspace,
            user_id=value,
        ).exists()

        if not is_member:
            raise ValidationError(
                f"User {value} is not a member of the workspace and cannot "
                f"be assigned to field {instance.id}.",
                code="invalid",
            )

        return value

    def get_serializer_field(self, instance, **kwargs):
        kwargs.setdefault("required", False)
        return serializers.IntegerField(
            allow_null=True,
            **kwargs,
        )

    def to_baserow_formula_type(self, field) -> BaserowFormulaType:
        return BaserowFormulaTextType(nullable=True)

    def get_value_for_filter(self, row, field):
        return getattr(row, field.db_column)
