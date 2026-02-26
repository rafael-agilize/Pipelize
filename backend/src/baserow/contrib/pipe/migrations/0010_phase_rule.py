# Generated manually for Phase 04 Plan 01 — PhaseRule polymorphic model

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("contenttypes", "0002_remove_content_type_name"),
        ("pipe", "0009_rename_pipe_card_pipe_cu_idx_pipe_card_pipe_id_a71b1b_idx_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="PhaseRule",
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
                ("is_active", models.BooleanField(default=True, help_text="Allows to enable/disable a phase rule without deleting it.")),
                (
                    "content_type",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="phase_rule",
                        to="contenttypes.contenttype",
                        verbose_name="content type",
                    ),
                ),
                (
                    "phase",
                    models.ForeignKey(
                        help_text="The phase this rule governs (exit rules).",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="rules",
                        to="pipe.phase",
                    ),
                ),
            ],
            options={
                "db_table": "pipe_phase_rule",
                "ordering": ["id"],
            },
        ),
        migrations.CreateModel(
            name="RequiredFieldRule",
            fields=[
                (
                    "phaserule_ptr",
                    models.OneToOneField(
                        auto_created=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        parent_link=True,
                        primary_key=True,
                        serialize=False,
                        to="pipe.phaserule",
                    ),
                ),
                (
                    "field_id",
                    models.PositiveIntegerField(
                        help_text="The pipe field ID that must be non-empty before exit."
                    ),
                ),
                (
                    "direction",
                    models.CharField(
                        choices=[
                            ("forward", "Forward only"),
                            ("any", "Any direction"),
                        ],
                        default="forward",
                        help_text="Whether this rule applies only to forward moves or any direction.",
                        max_length=16,
                    ),
                ),
            ],
            options={
                "db_table": "pipe_required_field_rule",
            },
            bases=("pipe.phaserule",),
        ),
    ]
