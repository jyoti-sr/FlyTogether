from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("journeys", "0011_backfill_existing_email_verification"),
    ]

    operations = [
        migrations.AddField(
            model_name="journey",
            name="layover_airport",
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name="journey",
            name="layover_terminal",
            field=models.CharField(blank=True, max_length=30),
        ),
    ]
