import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("pipe", "0003_cpf_cnpj_connector_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="pipe",
            name="next_card_number",
            field=models.PositiveIntegerField(default=1),
        ),
        migrations.CreateModel(
            name="Phase",
            fields=[
                (
                    "id",
                    models.AutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "created_on",
                    models.DateTimeField(default=django.utils.timezone.now, editable=False),
                ),
                (
                    "updated_on",
                    models.DateTimeField(default=django.utils.timezone.now, editable=False),
                ),
                ("name", models.CharField(max_length=255)),
                ("order", models.PositiveIntegerField(default=1)),
                ("is_done_phase", models.BooleanField(default=False)),
                ("field_visibility", models.JSONField(default=dict)),
                (
                    "pipe",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="phases",
                        to="pipe.pipe",
                    ),
                ),
            ],
            options={
                "ordering": ("order",),
            },
        ),
    ]
