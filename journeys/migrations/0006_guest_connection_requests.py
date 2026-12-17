from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("journeys", "0005_userprofile")]
    operations = [
        migrations.AlterField(model_name="connectionrequest", name="requester", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="sent_connection_requests", to=settings.AUTH_USER_MODEL)),
        migrations.AddField(model_name="connectionrequest", name="requester_name", field=models.CharField(blank=True, max_length=150)),
        migrations.AddField(model_name="connectionrequest", name="requester_email", field=models.EmailField(blank=True, max_length=254)),
        migrations.AddField(model_name="connectionrequest", name="requester_phone", field=models.CharField(blank=True, max_length=30)),
    ]
