# Generated manually for Phase 06 Plan 01 — StartForm model

import secrets

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("pipe", "0012_sla_automation_nodes"),
    ]

    operations = [
        migrations.CreateModel(
            name="StartForm",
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
                    "title",
                    models.CharField(blank=True, db_default="", max_length=255),
                ),
                (
                    "description",
                    models.TextField(blank=True, db_default=""),
                ),
                (
                    "field_options",
                    models.JSONField(default=list),
                ),
                (
                    "public",
                    models.BooleanField(db_index=True, default=False),
                ),
                (
                    "token",
                    models.SlugField(
                        default=secrets.token_urlsafe,
                        unique=True,
                    ),
                ),
                (
                    "pipe",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="start_form",
                        to="pipe.pipe",
                    ),
                ),
            ],
            options={
                "app_label": "pipe",
            },
        ),
    ]
