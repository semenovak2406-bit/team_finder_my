from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('users', '0001_initial'),
                    ('projects', '0001_initial')]
    operations = [
        migrations.AddField(
            model_name='user',
            name='skills',
            field=models.ManyToManyField(
                blank=True,
                related_name='users',
                to='projects.skill'
            )
        ),
    ]
