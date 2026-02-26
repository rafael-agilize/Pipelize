from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("pipe", "0013_start_form")]

    operations = [
        migrations.AddIndex(
            model_name="card",
            index=models.Index(
                fields=["current_phase", "trashed"],
                name="pipe_card_kanban_idx",
            ),
        ),
    ]
