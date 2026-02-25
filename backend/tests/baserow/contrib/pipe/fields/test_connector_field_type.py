"""
Tests for ConnectorFieldType.

RED phase: All tests fail until ConnectorFieldType and ConnectorField are implemented.

The ConnectorField links rows to either Database Table rows or Pipe cards.
Phase 1 implementation: field is registered with target_type and two nullable FKs.
The ManyToMany through-table for actual record linking is Phase 2+ work.

Key rules tested here:
- Field registered in field_type_registry
- ConnectorField can be created on a table
- Field has target_type choices: 'table' and 'pipe'
- Field stores linked record IDs as JSONField for Phase 1
- Cascade behavior: deleting target nullifies FK (SET_NULL)
- Empty/no links is valid
"""
import pytest

from baserow.contrib.database.fields.registries import field_type_registry


@pytest.mark.django_db
def test_connector_field_type_registered():
    """ConnectorFieldType must be registered in field_type_registry."""
    field_type = field_type_registry.get("connector")
    assert field_type is not None
    assert field_type.type == "connector"


@pytest.mark.django_db
def test_connector_field_create(data_fixture):
    """A ConnectorField can be created on a table."""
    from baserow.contrib.pipe.fields.models import ConnectorField

    table = data_fixture.create_database_table()
    field = ConnectorField.objects.create(
        table=table,
        name="Links",
        order=0,
        tsvector_column_created=True,
    )
    assert field.id is not None
    assert field.name == "Links"


@pytest.mark.django_db
def test_connector_field_target_types(data_fixture):
    """
    ConnectorField must support 'table' and 'pipe' as target_type choices.
    Default target_type must be 'table'.
    """
    from baserow.contrib.pipe.fields.models import ConnectorField

    table = data_fixture.create_database_table()
    field = ConnectorField.objects.create(
        table=table,
        name="Links",
        order=0,
        tsvector_column_created=True,
    )
    # Default target_type is 'table'
    assert field.target_type == "table"

    # Can be set to 'pipe'
    field.target_type = "pipe"
    field.save()
    field.refresh_from_db()
    assert field.target_type == "pipe"


@pytest.mark.django_db
def test_connector_field_model_field(data_fixture):
    """
    ConnectorFieldType.get_model_field() returns a JSONField for Phase 1.
    This stores linked record IDs as a list.
    """
    from django.db import models as django_models

    from baserow.contrib.pipe.fields.field_types import ConnectorFieldType
    from baserow.contrib.pipe.fields.models import ConnectorField

    table = data_fixture.create_database_table()
    field = ConnectorField.objects.create(
        table=table,
        name="Links",
        order=0,
        tsvector_column_created=True,
    )
    field_type = ConnectorFieldType()
    model_field = field_type.get_model_field(field)
    assert isinstance(model_field, django_models.JSONField)


@pytest.mark.django_db
def test_connector_field_cascade_delete(data_fixture):
    """
    Deleting the target table must SET_NULL on connector_target_table FK
    (not CASCADE delete) — Pitfall 4 from RESEARCH.md.
    """
    from baserow.contrib.pipe.fields.models import ConnectorField

    source_table = data_fixture.create_database_table()
    target_table = data_fixture.create_database_table()

    field = ConnectorField.objects.create(
        table=source_table,
        name="Links",
        order=0,
        tsvector_column_created=True,
        connector_target_table=target_table,
        target_type="table",
    )
    assert field.connector_target_table == target_table

    # Delete target table — ConnectorField must survive (SET_NULL)
    target_table.delete()
    field.refresh_from_db()
    # connector_target_table FK is SET_NULL — ConnectorField still exists
    assert field.connector_target_table is None
    assert field.id is not None


@pytest.mark.django_db
def test_connector_field_empty_value(data_fixture):
    """Empty/no links (None or empty list) is valid."""
    from baserow.contrib.pipe.fields.field_types import ConnectorFieldType
    from baserow.contrib.pipe.fields.models import ConnectorField

    table = data_fixture.create_database_table()
    field = ConnectorField.objects.create(
        table=table,
        name="Links",
        order=0,
        tsvector_column_created=True,
    )
    field_type = ConnectorFieldType()

    # None is valid
    result = field_type.prepare_value_for_db(field, None)
    assert result is None or result == []

    # Empty list is valid
    result = field_type.prepare_value_for_db(field, [])
    assert result is None or result == []
