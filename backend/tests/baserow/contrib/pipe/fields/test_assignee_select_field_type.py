"""
Tests for AssigneeSelectFieldType.

RED phase: All tests fail until AssigneeSelectFieldType and AssigneeSelectField are implemented.
"""
import pytest

from django.core.exceptions import ValidationError

from baserow.contrib.database.fields.registries import field_type_registry


@pytest.mark.django_db
def test_assignee_select_field_type_registered():
    """AssigneeSelectFieldType must be registered in field_type_registry."""
    field_type = field_type_registry.get("assignee_select")
    assert field_type is not None
    assert field_type.type == "assignee_select"


@pytest.mark.django_db
def test_assignee_select_field_create(data_fixture):
    """An AssigneeSelectField can be created on a table."""
    from baserow.contrib.pipe.fields.models import AssigneeSelectField

    table = data_fixture.create_database_table()
    field = AssigneeSelectField.objects.create(
        table=table,
        name="Assignee",
        order=0,
        tsvector_column_created=True,
    )
    assert field.id is not None
    assert field.name == "Assignee"
    assert AssigneeSelectField.objects.filter(pk=field.pk).exists()


@pytest.mark.django_db
def test_assignee_select_field_assign_workspace_member(data_fixture):
    """A workspace member can be assigned (prepare_value_for_db returns the user id)."""
    from baserow.contrib.pipe.fields.field_types import AssigneeSelectFieldType
    from baserow.contrib.pipe.fields.models import AssigneeSelectField

    workspace = data_fixture.create_workspace()
    user = data_fixture.create_user(workspace=workspace)
    database = data_fixture.create_database_application(workspace=workspace)
    table = data_fixture.create_database_table(database=database)

    field = AssigneeSelectField.objects.create(
        table=table,
        name="Assignee",
        order=0,
        tsvector_column_created=True,
    )

    field_type = AssigneeSelectFieldType()
    result = field_type.prepare_value_for_db(field, user.id)
    assert result == user.id


@pytest.mark.django_db
def test_assignee_select_field_assign_none(data_fixture):
    """Assigning None (unassigned) must be valid and return None."""
    from baserow.contrib.pipe.fields.field_types import AssigneeSelectFieldType
    from baserow.contrib.pipe.fields.models import AssigneeSelectField

    table = data_fixture.create_database_table()
    field = AssigneeSelectField.objects.create(
        table=table,
        name="Assignee",
        order=0,
        tsvector_column_created=True,
    )
    field_type = AssigneeSelectFieldType()
    result = field_type.prepare_value_for_db(field, None)
    assert result is None


@pytest.mark.django_db
def test_assignee_select_field_reject_non_workspace_member(data_fixture):
    """Assigning a user who is NOT in the workspace must raise ValidationError."""
    from baserow.contrib.pipe.fields.field_types import AssigneeSelectFieldType
    from baserow.contrib.pipe.fields.models import AssigneeSelectField

    workspace = data_fixture.create_workspace()
    # outsider belongs to a DIFFERENT workspace
    outsider_workspace = data_fixture.create_workspace()
    outsider = data_fixture.create_user(workspace=outsider_workspace)

    database = data_fixture.create_database_application(workspace=workspace)
    table = data_fixture.create_database_table(database=database)

    field = AssigneeSelectField.objects.create(
        table=table,
        name="Assignee",
        order=0,
        tsvector_column_created=True,
    )

    field_type = AssigneeSelectFieldType()
    with pytest.raises(ValidationError):
        field_type.prepare_value_for_db(field, outsider.id)


@pytest.mark.django_db
def test_assignee_select_field_get_model_field(data_fixture):
    """get_model_field must return an IntegerField (stores user_id as integer)."""
    from django.db import models as django_models

    from baserow.contrib.pipe.fields.field_types import AssigneeSelectFieldType
    from baserow.contrib.pipe.fields.models import AssigneeSelectField

    table = data_fixture.create_database_table()
    field = AssigneeSelectField.objects.create(
        table=table,
        name="Assignee",
        order=0,
        tsvector_column_created=True,
    )
    field_type = AssigneeSelectFieldType()
    model_field = field_type.get_model_field(field)
    assert isinstance(model_field, django_models.IntegerField)
    assert model_field.null is True
