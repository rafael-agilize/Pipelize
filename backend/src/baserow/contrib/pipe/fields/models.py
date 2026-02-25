"""
Field models for the Pipe application type.
"""
from django.db import models

from baserow.contrib.database.fields.models import Field

CURRENCY_CHOICES = [("BRL", "BRL"), ("USD", "USD"), ("EUR", "EUR")]


class CurrencyField(Field):
    """
    A field that stores monetary values with a fixed currency per field instance.

    All cells in the field share the same currency code. Values are stored as
    Decimal(20,2) to avoid floating-point precision loss.

    Supported currencies at launch: BRL, USD, EUR.
    """

    currency = models.CharField(
        max_length=3,
        choices=CURRENCY_CHOICES,
        default="USD",
        help_text="The fixed currency for all cells in this field.",
    )

    class Meta:
        app_label = "pipe"


class AssigneeSelectField(Field):
    """
    A field that stores a single workspace member as the assignee for a row.

    The assigned user must be a member of the same workspace as the table.
    The actual user_id is stored as an integer column in the dynamic table.

    Assignment notifications are deferred to Phase 2 (requires card activity
    infrastructure, CARD-07).
    """

    class Meta:
        app_label = "pipe"


# ---------------------------------------------------------------------------
# CPFField
# ---------------------------------------------------------------------------


class CPFField(Field):
    """
    A field that stores a Brazilian CPF (Cadastro de Pessoas Físicas) number.

    CPF is an 11-digit individual taxpayer ID with a two-digit checksum.
    Values are stored as raw digits only (formatting is stripped at save time).
    Max length is 14 characters to accommodate the formatted representation
    "000.000.000-00" during transit — only raw digits are stored.

    Validation is non-blocking: invalid CPF values are stored but the frontend
    shows a visual warning (CONTEXT.md decision).
    """

    class Meta:
        app_label = "pipe"


# ---------------------------------------------------------------------------
# CNPJField
# ---------------------------------------------------------------------------


class CNPJField(Field):
    """
    A field that stores a Brazilian CNPJ (Cadastro Nacional da Pessoa Jurídica) number.

    CNPJ is a 14-digit company taxpayer ID with a two-digit checksum.
    Values are stored as raw digits only (formatting is stripped at save time).
    Max length is 18 characters to accommodate the formatted representation
    "00.000.000/0000-00" during transit — only raw digits are stored.

    Validation is non-blocking: invalid CNPJ values are stored but the frontend
    shows a visual warning (CONTEXT.md decision).
    """

    class Meta:
        app_label = "pipe"


# ---------------------------------------------------------------------------
# ConnectorField
# ---------------------------------------------------------------------------

CONNECTOR_TARGET_CHOICES = [("table", "Table"), ("pipe", "Pipe")]


class ConnectorField(Field):
    """
    A field that links rows to either Database Table rows or Pipe cards.

    Phase 1 implementation:
    - target_type indicates which of the two nullable FKs is active
    - connector_target_table points to a Database Table
    - connector_target_pipe points to a Pipe application
    - Actual linked record IDs are stored as JSON in the dynamic table column

    The full ManyToMany through-table implementation (for Phase 2+) will replace
    the JSON storage with a proper through-table with CASCADE on both FKs (Pitfall 4).

    Both FKs use SET_NULL on delete so that deleting a target does NOT cascade-delete
    the ConnectorField itself.
    """

    target_type = models.CharField(
        max_length=10,
        choices=CONNECTOR_TARGET_CHOICES,
        default="table",
        help_text="Indicates whether this connector links to a database table or a pipe.",
    )
    connector_target_table = models.ForeignKey(
        "database.Table",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="connector_fields_targeting",
        help_text="The database table this connector field links to (when target_type='table').",
    )
    connector_target_pipe = models.ForeignKey(
        "pipe.Pipe",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="connector_fields_targeting",
        help_text="The pipe this connector field links to (when target_type='pipe').",
    )

    class Meta:
        app_label = "pipe"
