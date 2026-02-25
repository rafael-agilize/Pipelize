"""
Migration to add CPFField, CNPJField, and ConnectorField models.

These are field type models that extend database.Field via polymorphic inheritance.
They store field configuration metadata (not row data — row data is stored in
dynamically-generated table columns via get_model_field()).

ConnectorField has two nullable FKs (SET_NULL on delete) to avoid cascade-deleting
the ConnectorField when a linked target is removed (Pitfall 4 from RESEARCH.md).
"""
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("pipe", "0002_currency_and_assignee_fields"),
        ("database", "0204_add_row_exists_not_trashed_function"),
    ]

    operations = [
        migrations.CreateModel(
            name="CPFField",
            fields=[
                (
                    "field_ptr",
                    models.OneToOneField(
                        auto_created=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        parent_link=True,
                        primary_key=True,
                        serialize=False,
                        to="database.field",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
            bases=("database.field",),
        ),
        migrations.CreateModel(
            name="CNPJField",
            fields=[
                (
                    "field_ptr",
                    models.OneToOneField(
                        auto_created=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        parent_link=True,
                        primary_key=True,
                        serialize=False,
                        to="database.field",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
            bases=("database.field",),
        ),
        migrations.CreateModel(
            name="ConnectorField",
            fields=[
                (
                    "field_ptr",
                    models.OneToOneField(
                        auto_created=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        parent_link=True,
                        primary_key=True,
                        serialize=False,
                        to="database.field",
                    ),
                ),
                (
                    "target_type",
                    models.CharField(
                        choices=[("table", "Table"), ("pipe", "Pipe")],
                        default="table",
                        help_text="Indicates whether this connector links to a database table or a pipe.",
                        max_length=10,
                    ),
                ),
                (
                    "connector_target_table",
                    models.ForeignKey(
                        blank=True,
                        help_text="The database table this connector field links to (when target_type='table').",
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="connector_fields_targeting",
                        to="database.table",
                    ),
                ),
                (
                    "connector_target_pipe",
                    models.ForeignKey(
                        blank=True,
                        help_text="The pipe this connector field links to (when target_type='pipe').",
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="connector_fields_targeting",
                        to="pipe.pipe",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
            bases=("database.field",),
        ),
    ]
