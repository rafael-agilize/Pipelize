"""
Field types for the Pipe application type.

Implements CurrencyFieldType, AssigneeSelectFieldType, CPFFieldType,
CNPJFieldType, and ConnectorFieldType.
"""
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import models

from rest_framework import serializers

from baserow.contrib.database.fields.registries import FieldType
from baserow.contrib.database.formula import (
    BaserowFormulaCharType,
    BaserowFormulaNumberType,
    BaserowFormulaTextType,
    BaserowFormulaType,
)

from .models import (
    AssigneeSelectField,
    CNPJField,
    CPFField,
    ConnectorField,
    CurrencyField,
)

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
        kwargs.setdefault("allow_null", True)
        return serializers.DecimalField(
            max_digits=20,
            decimal_places=2,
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
        kwargs.setdefault("allow_null", True)
        return serializers.IntegerField(
            **kwargs,
        )

    def to_baserow_formula_type(self, field) -> BaserowFormulaType:
        return BaserowFormulaTextType(nullable=True)

    def get_value_for_filter(self, row, field):
        return getattr(row, field.db_column)


# ---------------------------------------------------------------------------
# CPF/CNPJ Pure Python validation helpers (no external libraries)
# ---------------------------------------------------------------------------


def _validate_cpf(cpf: str) -> bool:
    """
    Validate a Brazilian CPF number using the official checksum algorithm.

    Accepts both formatted ("529.982.247-25") and raw digits ("52998224725").
    Returns True only if the CPF is valid.

    Pitfall 2: All-same-digit CPFs (000.000.000-00 etc.) are ALWAYS invalid
    even though they may pass the raw checksum formula.
    """
    digits = [int(c) for c in cpf if c.isdigit()]
    if len(digits) != 11:
        return False
    if len(set(digits)) == 1:  # all same digit is invalid (Pitfall 2)
        return False
    # First check digit
    s = sum(d * w for d, w in zip(digits[:9], range(10, 1, -1)))
    r = (s * 10) % 11
    if r == 10:
        r = 0
    if r != digits[9]:
        return False
    # Second check digit
    s = sum(d * w for d, w in zip(digits[:10], range(11, 1, -1)))
    r = (s * 10) % 11
    if r == 10:
        r = 0
    return r == digits[10]


def _validate_cnpj(cnpj: str) -> bool:
    """
    Validate a Brazilian CNPJ number using the official checksum algorithm.

    Accepts both formatted ("11.222.333/0001-81") and raw digits ("11222333000181").
    Returns True only if the CNPJ is valid.

    Pitfall 2: All-same-digit CNPJs are ALWAYS invalid.
    """
    digits = [int(c) for c in cnpj if c.isdigit()]
    if len(digits) != 14:
        return False
    if len(set(digits)) == 1:  # all same digit is invalid (Pitfall 2)
        return False
    weights1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    weights2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    s = sum(d * w for d, w in zip(digits[:12], weights1))
    r = s % 11
    check1 = 0 if r < 2 else 11 - r
    if check1 != digits[12]:
        return False
    s = sum(d * w for d, w in zip(digits[:13], weights2))
    r = s % 11
    check2 = 0 if r < 2 else 11 - r
    return check2 == digits[13]


def _format_cpf(digits: str) -> str:
    """
    Format raw CPF digits "52998224725" as "529.982.247-25".

    Assumes exactly 11 digits are provided.
    """
    d = "".join(c for c in digits if c.isdigit())
    if len(d) != 11:
        return digits
    return f"{d[0:3]}.{d[3:6]}.{d[6:9]}-{d[9:11]}"


def _format_cnpj(digits: str) -> str:
    """
    Format raw CNPJ digits "11222333000181" as "11.222.333/0001-81".

    Assumes exactly 14 digits are provided.
    """
    d = "".join(c for c in digits if c.isdigit())
    if len(d) != 14:
        return digits
    return f"{d[0:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:14]}"


# ---------------------------------------------------------------------------
# CPFFieldType
# ---------------------------------------------------------------------------


class CPFFieldType(FieldType):
    """
    Field type for storing Brazilian CPF (individual taxpayer ID) numbers.

    - Strips formatting on save, stores raw digits only
    - Validates using pure Python algorithm (no external libraries)
    - Non-blocking: invalid CPF values are stored; frontend shows visual warning
    - All-same-digit CPFs are always invalid (Pitfall 2)
    - Max stored length: 11 raw digits; max_length=14 for formatted transit value
    """

    type = "cpf"
    model_class = CPFField
    MAX_CPF_LENGTH = 14  # formatted "000.000.000-00"

    def get_model_field(self, instance, **kwargs):
        return models.CharField(
            default="",
            blank=True,
            null=True,
            max_length=self.MAX_CPF_LENGTH,
            **kwargs,
        )

    def prepare_value_for_db(self, instance, value):
        """
        Strip formatting and store raw digits only.

        Non-blocking: invalid CPF values are stored as-is (raw digits).
        Validation status is a frontend concern.
        Returns None for None input, empty string for empty string input.
        """
        if value is None:
            return None
        if value == "":
            return ""
        # Strip all non-digit characters
        raw = "".join(c for c in str(value) if c.isdigit())
        return raw

    def get_serializer_field(self, instance, **kwargs):
        kwargs.setdefault("required", False)
        kwargs.setdefault("allow_blank", True)
        kwargs.setdefault("allow_null", True)
        return serializers.CharField(
            max_length=self.MAX_CPF_LENGTH,
            **kwargs,
        )

    def get_export_value(self, value, field_object, rich_value=False):
        if not value:
            return value if rich_value else ""
        raw = "".join(c for c in str(value) if c.isdigit())
        if len(raw) == 11:
            return _format_cpf(raw)
        return value

    def to_baserow_formula_type(self, field) -> BaserowFormulaType:
        return BaserowFormulaCharType(nullable=True)

    def get_value_for_filter(self, row, field):
        return getattr(row, field.db_column)


# ---------------------------------------------------------------------------
# CNPJFieldType
# ---------------------------------------------------------------------------


class CNPJFieldType(FieldType):
    """
    Field type for storing Brazilian CNPJ (company taxpayer ID) numbers.

    - Strips formatting on save, stores raw digits only
    - Validates using pure Python algorithm (no external libraries)
    - Non-blocking: invalid CNPJ values are stored; frontend shows visual warning
    - All-same-digit CNPJs are always invalid (Pitfall 2)
    - Max stored length: 14 raw digits; max_length=18 for formatted transit value
    """

    type = "cnpj"
    model_class = CNPJField
    MAX_CNPJ_LENGTH = 18  # formatted "00.000.000/0000-00"

    def get_model_field(self, instance, **kwargs):
        return models.CharField(
            default="",
            blank=True,
            null=True,
            max_length=self.MAX_CNPJ_LENGTH,
            **kwargs,
        )

    def prepare_value_for_db(self, instance, value):
        """
        Strip formatting and store raw digits only.

        Non-blocking: invalid CNPJ values are stored as-is (raw digits).
        Validation status is a frontend concern.
        Returns None for None input, empty string for empty string input.
        """
        if value is None:
            return None
        if value == "":
            return ""
        # Strip all non-digit characters
        raw = "".join(c for c in str(value) if c.isdigit())
        return raw

    def get_serializer_field(self, instance, **kwargs):
        kwargs.setdefault("required", False)
        kwargs.setdefault("allow_blank", True)
        kwargs.setdefault("allow_null", True)
        return serializers.CharField(
            max_length=self.MAX_CNPJ_LENGTH,
            **kwargs,
        )

    def get_export_value(self, value, field_object, rich_value=False):
        if not value:
            return value if rich_value else ""
        raw = "".join(c for c in str(value) if c.isdigit())
        if len(raw) == 14:
            return _format_cnpj(raw)
        return value

    def to_baserow_formula_type(self, field) -> BaserowFormulaType:
        return BaserowFormulaCharType(nullable=True)

    def get_value_for_filter(self, row, field):
        return getattr(row, field.db_column)


# ---------------------------------------------------------------------------
# ConnectorFieldType
# ---------------------------------------------------------------------------


class ConnectorFieldType(FieldType):
    """
    Field type for linking rows to Database Table rows or Pipe cards.

    Phase 1 implementation:
    - JSON storage for linked record IDs in dynamic table column
    - target_type, connector_target_table, connector_target_pipe stored on field model
    - Full ManyToMany through-table implementation deferred to Phase 2+

    Do NOT use GenericForeignKey (RESEARCH.md anti-pattern).
    FKs use SET_NULL on delete — ConnectorField survives target deletion (Pitfall 4).
    """

    type = "connector"
    model_class = ConnectorField
    allowed_fields = ["target_type", "connector_target_table", "connector_target_pipe"]
    serializer_field_names = ["target_type", "connector_target_table", "connector_target_pipe"]

    def get_model_field(self, instance, **kwargs):
        """
        Phase 1: Store linked record IDs as JSON list.
        Full through-table implementation is Phase 2+ work.
        """
        return models.JSONField(
            default=list,
            null=True,
            blank=True,
            **kwargs,
        )

    def prepare_value_for_db(self, instance, value):
        """
        Accept a list of record IDs or None.
        Returns None for None or empty input.
        """
        if value is None:
            return None
        if value == [] or value == "":
            return []
        if isinstance(value, list):
            return value
        return value

    def get_serializer_field(self, instance, **kwargs):
        kwargs.setdefault("required", False)
        kwargs.setdefault("allow_null", True)
        return serializers.ListField(
            child=serializers.IntegerField(),
            **kwargs,
        )

    def to_baserow_formula_type(self, field) -> BaserowFormulaType:
        return BaserowFormulaTextType(nullable=True)

    def get_value_for_filter(self, row, field):
        return getattr(row, field.db_column)
