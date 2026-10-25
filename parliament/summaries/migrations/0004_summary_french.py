from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('summaries', '0003_summary_json'),
    ]

    operations = [
        migrations.RenameField(
            model_name='summary',
            old_name='summary_text',
            new_name='summary_text_en',
        ),
        migrations.RenameField(
            model_name='summary',
            old_name='summary_json',
            new_name='summary_json_en',
        ),
        migrations.AddField(
            model_name='summary',
            name='summary_text_fr',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='summary',
            name='summary_json_fr',
            field=models.JSONField(blank=True, null=True),
        ),
    ]
