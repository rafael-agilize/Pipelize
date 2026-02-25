"""
Tests for CNPJFieldType.

RED phase: All tests fail until CNPJFieldType and CNPJField are implemented.

CNPJ is the Brazilian company taxpayer registry (Cadastro Nacional da Pessoa Jurídica).
It is a 14-digit number with a two-digit checksum validated by a specific algorithm.

Key rules tested here:
- All-same-digit CNPJs (00.000.000/0000-00, 11.111.111/1111-11, etc.) are INVALID
- Formatted and raw digit input are both accepted
- Invalid CNPJ values are stored (non-blocking validation per CONTEXT.md)
- Raw digits only are stored (formatting is stripped)
"""
import pytest

from baserow.contrib.database.fields.registries import field_type_registry


@pytest.mark.django_db
def test_cnpj_field_type_registered():
    """CNPJFieldType must be registered in field_type_registry."""
    field_type = field_type_registry.get("cnpj")
    assert field_type is not None
    assert field_type.type == "cnpj"


@pytest.mark.django_db
def test_cnpj_field_create(data_fixture):
    """A CNPJField can be created on a table."""
    from baserow.contrib.pipe.fields.models import CNPJField

    table = data_fixture.create_database_table()
    field = CNPJField.objects.create(
        table=table,
        name="CNPJ",
        order=0,
        tsvector_column_created=True,
    )
    assert field.id is not None
    assert field.name == "CNPJ"


@pytest.mark.django_db
def test_cnpj_valid_formatted(data_fixture):
    """'11.222.333/0001-81' is recognized as valid by _validate_cnpj."""
    from baserow.contrib.pipe.fields.field_types import _validate_cnpj

    assert _validate_cnpj("11.222.333/0001-81") is True


@pytest.mark.django_db
def test_cnpj_valid_raw_digits(data_fixture):
    """'11222333000181' (raw digits) is recognized as valid by _validate_cnpj."""
    from baserow.contrib.pipe.fields.field_types import _validate_cnpj

    assert _validate_cnpj("11222333000181") is True


@pytest.mark.django_db
def test_cnpj_invalid_checksum(data_fixture):
    """'11.222.333/0001-99' has an invalid checksum and is recognized as invalid."""
    from baserow.contrib.pipe.fields.field_types import _validate_cnpj

    assert _validate_cnpj("11.222.333/0001-99") is False


@pytest.mark.django_db
def test_cnpj_all_same_digits_rejected(data_fixture):
    """
    CNPJs with all same digits are technically passing the checksum algorithm but
    are considered invalid (Pitfall 2 from RESEARCH.md).
    """
    from baserow.contrib.pipe.fields.field_types import _validate_cnpj

    for digit in range(10):
        same_digit_cnpj = str(digit) * 14
        assert _validate_cnpj(same_digit_cnpj) is False, (
            f"All-same-digit CNPJ '{same_digit_cnpj}' should be invalid"
        )


@pytest.mark.django_db
def test_cnpj_strips_formatting(data_fixture):
    """
    prepare_value_for_db must strip dots, slashes, and dashes and store raw digits only.
    '11.222.333/0001-81' must be stored as '11222333000181'.
    """
    from baserow.contrib.pipe.fields.field_types import CNPJFieldType
    from baserow.contrib.pipe.fields.models import CNPJField

    table = data_fixture.create_database_table()
    field = CNPJField.objects.create(
        table=table,
        name="CNPJ",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CNPJFieldType()
    result = field_type.prepare_value_for_db(field, "11.222.333/0001-81")
    assert result == "11222333000181"


@pytest.mark.django_db
def test_cnpj_allows_invalid_save(data_fixture):
    """
    Per CONTEXT.md: 'Allow saving invalid values with visual warning — non-blocking
    data entry'. An invalid CNPJ checksum must NOT raise an error on save.
    """
    from baserow.contrib.pipe.fields.field_types import CNPJFieldType
    from baserow.contrib.pipe.fields.models import CNPJField

    table = data_fixture.create_database_table()
    field = CNPJField.objects.create(
        table=table,
        name="CNPJ",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CNPJFieldType()
    # '11.222.333/0001-99' is invalid (wrong checksum) — must NOT raise
    result = field_type.prepare_value_for_db(field, "11.222.333/0001-99")
    # Value is stored as raw digits (non-blocking)
    assert result == "11222333000199"


@pytest.mark.django_db
def test_cnpj_empty_value(data_fixture):
    """Empty string is valid (field is not required)."""
    from baserow.contrib.pipe.fields.field_types import CNPJFieldType
    from baserow.contrib.pipe.fields.models import CNPJField

    table = data_fixture.create_database_table()
    field = CNPJField.objects.create(
        table=table,
        name="CNPJ",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CNPJFieldType()
    result = field_type.prepare_value_for_db(field, "")
    assert result == "" or result is None


@pytest.mark.django_db
def test_cnpj_none_value(data_fixture):
    """None value is valid (field is not required)."""
    from baserow.contrib.pipe.fields.field_types import CNPJFieldType
    from baserow.contrib.pipe.fields.models import CNPJField

    table = data_fixture.create_database_table()
    field = CNPJField.objects.create(
        table=table,
        name="CNPJ",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CNPJFieldType()
    result = field_type.prepare_value_for_db(field, None)
    assert result is None
