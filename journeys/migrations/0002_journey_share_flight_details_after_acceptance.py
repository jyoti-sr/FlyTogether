from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("journeys", "0001_initial")]
    operations = [migrations.AddField(model_name="journey", name="share_flight_details_after_acceptance", field=models.BooleanField(default=False))]
