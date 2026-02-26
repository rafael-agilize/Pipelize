from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("pipe", "0015_pipe_field"),
    ]

    operations = [
        migrations.AlterField(
            model_name="card",
            name="sla_status",
            field=models.CharField(
                choices=[
                    ("on_time", "On Time"),
                    ("approaching", "Approaching"),
                    ("late", "Late"),
                    ("expired", "Expired"),
                ],
                db_index=True,
                default="on_time",
                max_length=11,
            ),
        ),
    ]
