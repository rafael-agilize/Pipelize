import decimal

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("pipe", "0002_phase"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Card",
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
                    models.DateTimeField(
                        default=django.utils.timezone.now, editable=False
                    ),
                ),
                (
                    "updated_on",
                    models.DateTimeField(
                        default=django.utils.timezone.now, editable=False
                    ),
                ),
                ("card_number", models.PositiveIntegerField()),
                ("data", models.JSONField(default=dict)),
                (
                    "order",
                    models.DecimalField(
                        decimal_places=20,
                        default=decimal.Decimal("1.0"),
                        max_digits=40,
                    ),
                ),
                ("trashed", models.BooleanField(db_index=True, default=False)),
                (
                    "created_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "current_phase",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="cards",
                        to="pipe.phase",
                    ),
                ),
                (
                    "pipe",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="cards",
                        to="pipe.pipe",
                    ),
                ),
            ],
            options={
                "ordering": ("order", "id"),
            },
        ),
        migrations.AddIndex(
            model_name="card",
            index=models.Index(
                fields=["pipe", "current_phase", "order"],
                name="pipe_card_pipe_cu_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="card",
            index=models.Index(
                fields=["pipe", "card_number"],
                name="pipe_card_pipe_cn_idx",
            ),
        ),
        migrations.AlterUniqueTogether(
            name="card",
            unique_together={("pipe", "card_number")},
        ),
        migrations.CreateModel(
            name="CardPhaseHistory",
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
                ("user_id", models.PositiveIntegerField(null=True)),
                (
                    "user_name",
                    models.CharField(blank=True, default="", max_length=150),
                ),
                ("event_type", models.CharField(max_length=64)),
                ("timestamp", models.DateTimeField(auto_now_add=True)),
                ("metadata", models.JSONField(default=dict)),
                (
                    "card",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="history",
                        to="pipe.card",
                    ),
                ),
            ],
            options={
                "ordering": ("-timestamp", "-id"),
            },
        ),
        migrations.AddIndex(
            model_name="cardphasehistory",
            index=models.Index(
                fields=["card", "-timestamp", "-id"],
                name="pipe_cardhistory_card_ts_idx",
            ),
        ),
    ]
