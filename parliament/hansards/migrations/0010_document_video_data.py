from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hansards', '0009_document_video_id'),
    ]

    operations = [
        migrations.AddField(
            model_name='document',
            name='video_data',
            field=models.JSONField(blank=True, editable=False, help_text='When statements start in the video, and its audio streams. Filled in when first needed.', null=True),
        ),
    ]
