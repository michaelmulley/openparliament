from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hansards', '0008_longer_most_frequent_word'),
    ]

    operations = [
        migrations.AddField(
            model_name='document',
            name='video_id',
            field=models.IntegerField(blank=True, help_text="ID of the video on Parliament's site (House debates only).", null=True),
        ),
    ]
