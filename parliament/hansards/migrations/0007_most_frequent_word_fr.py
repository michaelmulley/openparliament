from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hansards', '0006_django_upgrade_noop'),
    ]

    operations = [
        migrations.RenameField(
            model_name='document',
            old_name='most_frequent_word',
            new_name='most_frequent_word_en',
        ),
        migrations.AddField(
            model_name='document',
            name='most_frequent_word_fr',
            field=models.CharField(blank=True, max_length=20),
        ),
    ]
