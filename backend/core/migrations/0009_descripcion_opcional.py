from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0008_responsable_trabajo'),
    ]

    operations = [
        migrations.AlterField(
            model_name='trabajo',
            name='descripcion',
            field=models.TextField(blank=True),
        ),
    ]
