from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("pipe", "0014_card_kanban_sla_index"),
    ]

    operations = [
        migrations.CreateModel(
            name="PipeField",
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
                ("created_on", models.DateTimeField(auto_now_add=True)),
                ("updated_on", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=255)),
                (
                    "field_type",
                    models.CharField(
                        max_length=50,
                        choices=[
                            ("text", "Text"),
                            ("number", "Number"),
                            ("currency", "Currency"),
                            ("date", "Date"),
                            ("select", "Select"),
                            ("assignee", "Assignee"),
                            ("cpf", "CPF"),
                            ("cnpj", "CNPJ"),
                            ("email", "Email"),
                            ("url", "URL"),
                            ("phone", "Phone"),
                        ],
                    ),
                ),
                ("order", models.PositiveIntegerField(default=1)),
                ("required", models.BooleanField(default=False)),
                ("options", models.JSONField(blank=True, default=dict)),
                (
                    "pipe",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="fields",
                        to="pipe.pipe",
                    ),
                ),
            ],
            options={
                "ordering": ("order",),
            },
        ),
    ]
