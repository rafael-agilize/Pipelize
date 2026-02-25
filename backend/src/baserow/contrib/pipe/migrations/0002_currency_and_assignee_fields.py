"""
Migration to add CurrencyField and AssigneeSelectField models.

These are field type models that extend database.Field via polymorphic inheritance.
They store field configuration metadata (not row data — row data is stored in
dynamically-generated table columns via get_model_field()).
"""
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("pipe", "0001_initial"),
        ("database", "0204_add_row_exists_not_trashed_function"),
    ]

    operations = [
        migrations.CreateModel(
            name="CurrencyField",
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
                    "currency",
                    models.CharField(
                        choices=[("BRL", "BRL"), ("USD", "USD"), ("EUR", "EUR")],
                        default="USD",
                        help_text="The fixed currency for all cells in this field.",
                        max_length=3,
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
            bases=("database.field",),
        ),
        migrations.CreateModel(
            name="AssigneeSelectField",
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
    ]
