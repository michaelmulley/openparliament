from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hansards', '0007_most_frequent_word_fr'),
    ]

    operations = [
        migrations.AlterField(
            model_name='document',
            name='most_frequent_word_en',
            field=models.CharField(blank=True, max_length=50),
        ),
        migrations.AlterField(
            model_name='document',
            name='most_frequent_word_fr',
            field=models.CharField(blank=True, max_length=50),
        ),
    ]
