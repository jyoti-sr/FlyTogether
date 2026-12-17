from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("journeys", "0009_emailverificationcode"),
    ]

    operations = [
        migrations.AlterField(
            model_name="userprofile",
            name="languages",
            field=models.TextField(blank=True),
        ),
    ]
