"""
Tests for CPFFieldType.

RED phase: All tests fail until CPFFieldType and CPFField are implemented.

CPF is the Brazilian individual taxpayer registry (Cadastro de Pessoas Físicas).
It is an 11-digit number with a two-digit checksum validated by a specific algorithm.

Key rules tested here:
- All-same-digit CPFs (000.000.000-00, 111.111.111-11, etc.) are INVALID (Pitfall 2)
- Formatted and raw digit input are both accepted
- Invalid CPF values are stored (non-blocking validation per CONTEXT.md)
- Raw digits only are stored (formatting is stripped)
"""
import pytest

from baserow.contrib.database.fields.registries import field_type_registry


@pytest.mark.django_db
def test_cpf_field_type_registered():
    """CPFFieldType must be registered in field_type_registry."""
    field_type = field_type_registry.get("cpf")
    assert field_type is not None
    assert field_type.type == "cpf"


@pytest.mark.django_db
def test_cpf_field_create(data_fixture):
    """A CPFField can be created on a table."""
    from baserow.contrib.pipe.fields.models import CPFField

    table = data_fixture.create_database_table()
    field = CPFField.objects.create(
        table=table,
        name="CPF",
        order=0,
        tsvector_column_created=True,
    )
    assert field.id is not None
    assert field.name == "CPF"


@pytest.mark.django_db
def test_cpf_valid_formatted(data_fixture):
    """'529.982.247-25' is recognized as valid by _validate_cpf."""
    from baserow.contrib.pipe.fields.field_types import _validate_cpf

    assert _validate_cpf("529.982.247-25") is True


@pytest.mark.django_db
def test_cpf_valid_raw_digits(data_fixture):
    """'52998224725' (raw digits) is recognized as valid by _validate_cpf."""
    from baserow.contrib.pipe.fields.field_types import _validate_cpf

    assert _validate_cpf("52998224725") is True


@pytest.mark.django_db
def test_cpf_invalid_checksum(data_fixture):
    """'529.982.247-99' has an invalid checksum and is recognized as invalid."""
    from baserow.contrib.pipe.fields.field_types import _validate_cpf

    assert _validate_cpf("529.982.247-99") is False


@pytest.mark.django_db
def test_cpf_all_same_digits_rejected(data_fixture):
    """
    CPFs with all same digits (000.000.000-00 through 999.999.999-99) are
    technically passing the checksum algorithm but are considered invalid
    (Pitfall 2 from RESEARCH.md).
    """
    from baserow.contrib.pipe.fields.field_types import _validate_cpf

    for digit in range(10):
        same_digit_cpf = str(digit) * 11
        assert _validate_cpf(same_digit_cpf) is False, (
            f"All-same-digit CPF '{same_digit_cpf}' should be invalid"
        )
        # Also test formatted variant for digits 0-9
        formatted = f"{digit*3:03d}.{digit*3:03d}.{digit*3:03d}-{digit*2:02d}"
        # Just ensure raw check is enough — _validate_cpf strips formatting
        raw = str(digit) * 11
        assert _validate_cpf(raw) is False


@pytest.mark.django_db
def test_cpf_too_short(data_fixture):
    """'123' (less than 11 digits) is recognized as invalid."""
    from baserow.contrib.pipe.fields.field_types import _validate_cpf

    assert _validate_cpf("123") is False


@pytest.mark.django_db
def test_cpf_too_long(data_fixture):
    """A 12-digit string is recognized as invalid."""
    from baserow.contrib.pipe.fields.field_types import _validate_cpf

    assert _validate_cpf("529982247250") is False  # 12 digits


@pytest.mark.django_db
def test_cpf_strips_formatting(data_fixture):
    """
    prepare_value_for_db must strip dots and dashes and store raw digits only.
    '529.982.247-25' must be stored as '52998224725'.
    """
    from baserow.contrib.pipe.fields.field_types import CPFFieldType
    from baserow.contrib.pipe.fields.models import CPFField

    table = data_fixture.create_database_table()
    field = CPFField.objects.create(
        table=table,
        name="CPF",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CPFFieldType()
    result = field_type.prepare_value_for_db(field, "529.982.247-25")
    assert result == "52998224725"


@pytest.mark.django_db
def test_cpf_accepts_formatted_paste(data_fixture):
    """Formatted CPF '529.982.247-25' is accepted and stored as raw digits."""
    from baserow.contrib.pipe.fields.field_types import CPFFieldType
    from baserow.contrib.pipe.fields.models import CPFField

    table = data_fixture.create_database_table()
    field = CPFField.objects.create(
        table=table,
        name="CPF",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CPFFieldType()
    result = field_type.prepare_value_for_db(field, "529.982.247-25")
    # Accept (no exception raised) and return raw digits
    assert result is not None
    assert len(result) == 11


@pytest.mark.django_db
def test_cpf_allows_invalid_save(data_fixture):
    """
    Per CONTEXT.md: 'Allow saving invalid values with visual warning — non-blocking
    data entry'. An invalid CPF checksum must NOT raise an error on save.
    The invalid value is stored (validation warning is frontend-only).
    """
    from baserow.contrib.pipe.fields.field_types import CPFFieldType
    from baserow.contrib.pipe.fields.models import CPFField

    table = data_fixture.create_database_table()
    field = CPFField.objects.create(
        table=table,
        name="CPF",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CPFFieldType()
    # '529.982.247-99' is an invalid CPF (wrong checksum) — must NOT raise
    result = field_type.prepare_value_for_db(field, "529.982.247-99")
    # Value is stored as raw digits (non-blocking)
    assert result == "52998224799"


@pytest.mark.django_db
def test_cpf_empty_value(data_fixture):
    """Empty string is valid (field is not required)."""
    from baserow.contrib.pipe.fields.field_types import CPFFieldType
    from baserow.contrib.pipe.fields.models import CPFField

    table = data_fixture.create_database_table()
    field = CPFField.objects.create(
        table=table,
        name="CPF",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CPFFieldType()
    result = field_type.prepare_value_for_db(field, "")
    assert result == "" or result is None


@pytest.mark.django_db
def test_cpf_none_value(data_fixture):
    """None value is valid (field is not required)."""
    from baserow.contrib.pipe.fields.field_types import CPFFieldType
    from baserow.contrib.pipe.fields.models import CPFField

    table = data_fixture.create_database_table()
    field = CPFField.objects.create(
        table=table,
        name="CPF",
        order=0,
        tsvector_column_created=True,
    )
    field_type = CPFFieldType()
    result = field_type.prepare_value_for_db(field, None)
    assert result is None
