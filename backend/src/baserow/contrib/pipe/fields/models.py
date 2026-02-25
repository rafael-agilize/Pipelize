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
