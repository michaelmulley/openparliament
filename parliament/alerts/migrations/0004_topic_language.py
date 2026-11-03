from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('alerts', '0003_topic_matches'),
    ]

    operations = [
        migrations.AddField(
            model_name='topic',
            name='language',
            field=models.CharField(default='en', max_length=2),
        ),
        migrations.AlterField(
            model_name='topic',
            name='query',
            field=models.CharField(max_length=800),
        ),
        migrations.AlterUniqueTogether(
            name='topic',
            unique_together={('query', 'language')},
        ),
    ]
