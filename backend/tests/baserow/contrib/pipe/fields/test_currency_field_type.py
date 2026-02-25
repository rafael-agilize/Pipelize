"""
Tests for CurrencyFieldType.

RED phase: All tests fail until CurrencyFieldType and CurrencyField are implemented.
"""
from decimal import Decimal

import pytest

from django.core.exceptions import ValidationError

from baserow.contrib.database.fields.registries import field_type_registry


@pytest.mark.django_db
def test_currency_field_type_registered():
    """CurrencyFieldType must be registered in field_type_registry."""
    field_type = field_type_registry.get("currency")
    assert field_type is not None
    assert field_type.type == "currency"


@pytest.mark.django_db
def test_currency_field_create_with_default_usd(data_fixture):
    """Creating a CurrencyField without specifying currency defaults to USD."""
    from baserow.contrib.pipe.fields.models import CurrencyField

    table = data_fixture.create_database_table()
    field = CurrencyField.objects.create(
        table=table,
        name="Price",
        order=0,
        tsvector_column_created=True,
    )
    assert field.currency == "USD"


@pytest.mark.django_db
def test_currency_field_create_with_brl(data_fixture):
    """Creating a CurrencyField with currency='BRL' stores the value correctly."""
    from baserow.contrib.pipe.fields.models import CurrencyField

    table = data_fixture.create_database_table()
    field = CurrencyField.objects.create(
        table=table,
        name="Preco",
        order=0,
        currency="BRL",
        tsvector_column_created=True,
    )
    assert field.currency == "BRL"


@pytest.mark.django_db
def test_currency_field_prepare_value_decimal(data_fixture):
    """Decimal('19.99') must be stored as Decimal('19.99')."""
    from baserow.contrib.pipe.fields.field_types import CurrencyFieldType
    from baserow.contrib.pipe.fields.models import CurrencyField

    table = data_fixture.create_database_table()
    field = CurrencyField.objects.create(
        table=table,
        name="Price",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CurrencyFieldType()
    result = field_type.prepare_value_for_db(field, Decimal("19.99"))
    assert result == Decimal("19.99")
    assert isinstance(result, Decimal)


@pytest.mark.django_db
def test_currency_field_prepare_value_string(data_fixture):
    """String '19.99' must be stored as Decimal('19.99')."""
    from baserow.contrib.pipe.fields.field_types import CurrencyFieldType
    from baserow.contrib.pipe.fields.models import CurrencyField

    table = data_fixture.create_database_table()
    field = CurrencyField.objects.create(
        table=table,
        name="Price",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CurrencyFieldType()
    result = field_type.prepare_value_for_db(field, "19.99")
    assert result == Decimal("19.99")
    assert isinstance(result, Decimal)


@pytest.mark.django_db
def test_currency_field_prepare_value_float_no_precision_loss(data_fixture):
    """Float 0.1 must be stored as Decimal('0.10') without floating-point precision loss."""
    from baserow.contrib.pipe.fields.field_types import CurrencyFieldType
    from baserow.contrib.pipe.fields.models import CurrencyField

    table = data_fixture.create_database_table()
    field = CurrencyField.objects.create(
        table=table,
        name="Price",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CurrencyFieldType()
    result = field_type.prepare_value_for_db(field, 0.1)
    # Must NOT have float precision error
    assert result == Decimal("0.10")
    # Ensure no precision bleed from float
    assert str(result) == "0.10"


@pytest.mark.django_db
def test_currency_field_prepare_value_none(data_fixture):
    """None must be stored as None."""
    from baserow.contrib.pipe.fields.field_types import CurrencyFieldType
    from baserow.contrib.pipe.fields.models import CurrencyField

    table = data_fixture.create_database_table()
    field = CurrencyField.objects.create(
        table=table,
        name="Price",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CurrencyFieldType()
    result = field_type.prepare_value_for_db(field, None)
    assert result is None


@pytest.mark.django_db
def test_currency_field_prepare_value_empty_string(data_fixture):
    """Empty string '' must be stored as None."""
    from baserow.contrib.pipe.fields.field_types import CurrencyFieldType
    from baserow.contrib.pipe.fields.models import CurrencyField

    table = data_fixture.create_database_table()
    field = CurrencyField.objects.create(
        table=table,
        name="Price",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CurrencyFieldType()
    result = field_type.prepare_value_for_db(field, "")
    assert result is None


@pytest.mark.django_db
def test_currency_field_quantize_two_decimal_places(data_fixture):
    """Decimal('19.999') must be quantized to Decimal('20.00')."""
    from baserow.contrib.pipe.fields.field_types import CurrencyFieldType
    from baserow.contrib.pipe.fields.models import CurrencyField

    table = data_fixture.create_database_table()
    field = CurrencyField.objects.create(
        table=table,
        name="Price",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CurrencyFieldType()
    result = field_type.prepare_value_for_db(field, Decimal("19.999"))
    assert result == Decimal("20.00")


@pytest.mark.django_db
def test_currency_field_invalid_value_raises(data_fixture):
    """Non-numeric string 'abc' must raise ValidationError."""
    from baserow.contrib.pipe.fields.field_types import CurrencyFieldType
    from baserow.contrib.pipe.fields.models import CurrencyField

    table = data_fixture.create_database_table()
    field = CurrencyField.objects.create(
        table=table,
        name="Price",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CurrencyFieldType()
    with pytest.raises(ValidationError):
        field_type.prepare_value_for_db(field, "abc")


@pytest.mark.django_db
def test_currency_field_serializer_field_names():
    """'currency' must appear in serializer_field_names."""
    field_type = field_type_registry.get("currency")
    assert "currency" in field_type.serializer_field_names


@pytest.mark.django_db
def test_currency_field_allowed_currencies(data_fixture):
    """Only BRL, USD, EUR are valid currency choices."""
    from baserow.contrib.pipe.fields.models import CURRENCY_CHOICES

    valid = [choice[0] for choice in CURRENCY_CHOICES]
    assert "BRL" in valid
    assert "USD" in valid
    assert "EUR" in valid
    # Exactly 3 currencies at launch
    assert len(valid) == 3
