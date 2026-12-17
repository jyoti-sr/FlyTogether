# Generated manually for the initial Journey table.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name="Journey",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("departure_city", models.CharField(max_length=100)),
                ("arrival_city", models.CharField(max_length=100)),
                ("departure_date", models.DateField()),
                ("airline", models.CharField(blank=True, max_length=100)),
                ("flight_number", models.CharField(blank=True, max_length=20)),
                ("languages_spoken", models.CharField(blank=True, max_length=200)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("traveller", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="journeys", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["departure_date", "departure_city"]},
        ),
    ]
