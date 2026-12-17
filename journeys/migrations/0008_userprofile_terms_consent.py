from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("journeys", "0007_notification"),
    ]

    operations = [
        migrations.AddField(
            model_name="userprofile",
            name="terms_accepted",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="terms_accepted_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
