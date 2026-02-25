import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("core", "0113_alter_notification_options_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="Pipe",
            fields=[
                (
                    "application_ptr",
                    models.OneToOneField(
                        auto_created=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        parent_link=True,
                        primary_key=True,
                        serialize=False,
                        to="core.application",
                    ),
                ),
                (
                    "description",
                    models.TextField(blank=True, db_default=""),
                ),
            ],
            options={
                "abstract": False,
            },
            bases=("core.application",),
        ),
    ]
