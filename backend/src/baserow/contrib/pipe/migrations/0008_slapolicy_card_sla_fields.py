import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("pipe", "0007_workcalendar"),
    ]

    operations = [
        migrations.CreateModel(
            name="SLAPolicy",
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
                    "phase_limit_hours",
                    models.PositiveIntegerField(
                        blank=True,
                        help_text=(
                            "Per-phase time limit in business hours. NULL = no phase limit."
                        ),
                        null=True,
                    ),
                ),
                (
                    "pipe_limit_hours",
                    models.PositiveIntegerField(
                        blank=True,
                        help_text=(
                            "End-to-end pipe time limit in business hours. NULL = no pipe limit."
                        ),
                        null=True,
                    ),
                ),
                (
                    "pipe",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="sla_policy",
                        to="pipe.pipe",
                    ),
                ),
            ],
            options={
                "app_label": "pipe",
            },
        ),
        migrations.AddField(
            model_name="card",
            name="sla_status",
            field=models.CharField(
                choices=[
                    ("on_time", "On Time"),
                    ("late", "Late"),
                    ("expired", "Expired"),
                ],
                db_index=True,
                default="on_time",
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name="card",
            name="sla_phase_deadline",
            field=models.DateTimeField(
                blank=True,
                help_text="UTC deadline for current phase SLA",
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="card",
            name="sla_pipe_deadline",
            field=models.DateTimeField(
                blank=True,
                help_text="UTC deadline for end-to-end pipe SLA",
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="card",
            name="sla_phase_entered_at",
            field=models.DateTimeField(
                blank=True,
                help_text="UTC timestamp when card entered current phase",
                null=True,
            ),
        ),
    ]
