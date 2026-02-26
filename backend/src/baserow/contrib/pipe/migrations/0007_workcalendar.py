import datetime

import django.db.models.deletion
from django.db import migrations, models

import baserow.contrib.pipe.models


class Migration(migrations.Migration):
    dependencies = [
        ("pipe", "0006_card_comment"),
    ]

    operations = [
        migrations.CreateModel(
            name="WorkCalendar",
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
                    "timezone",
                    models.CharField(default="America/Sao_Paulo", max_length=64),
                ),
                (
                    "work_start",
                    models.TimeField(default=datetime.time(9, 0)),
                ),
                (
                    "work_end",
                    models.TimeField(default=datetime.time(18, 0)),
                ),
                (
                    "working_days",
                    models.JSONField(
                        default=baserow.contrib.pipe.models.default_working_days,
                        help_text="List of ISO weekday ints (0=Mon ... 6=Sun)",
                    ),
                ),
                (
                    "state_subdiv",
                    models.CharField(blank=True, default="SP", max_length=2),
                ),
                (
                    "custom_holidays",
                    models.JSONField(blank=True, default=list),
                ),
                (
                    "pipe",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="work_calendar",
                        to="pipe.pipe",
                    ),
                ),
            ],
            options={
                "app_label": "pipe",
            },
        ),
    ]
