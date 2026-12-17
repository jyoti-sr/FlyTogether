from django.db import migrations


def add_existing_connection_activity(apps, schema_editor):
    ConnectionRequest = apps.get_model("journeys", "ConnectionRequest")
    Notification = apps.get_model("journeys", "Notification")

    for request in ConnectionRequest.objects.select_related("journey__traveller", "requester").exclude(requester__isnull=True):
        requester = request.requester
        traveller = request.journey.traveller
        sent_text = f"You sent a connection request to {traveller.username}."
        if not Notification.objects.filter(user=requester, text=sent_text).exists():
            notification = Notification.objects.create(user=requester, text=sent_text, link="/notifications/")
            Notification.objects.filter(pk=notification.pk).update(created_at=request.created_at)

        if request.status == "accepted" and request.responded_at:
            accepted_text = f"You accepted {requester.username}'s connection request."
            if not Notification.objects.filter(user=traveller, text=accepted_text).exists():
                notification = Notification.objects.create(user=traveller, text=accepted_text, link="/notifications/")
                Notification.objects.filter(pk=notification.pk).update(created_at=request.responded_at)

        if request.status == "declined" and request.responded_at:
            declined_text = f"You declined {requester.username}'s connection request."
            if not Notification.objects.filter(user=traveller, text=declined_text).exists():
                notification = Notification.objects.create(user=traveller, text=declined_text, link="/notifications/")
                Notification.objects.filter(pk=notification.pk).update(created_at=request.responded_at)


class Migration(migrations.Migration):
    dependencies = [
        ("journeys", "0012_journey_layover_airport_journey_layover_terminal"),
    ]

    operations = [
        migrations.RunPython(add_existing_connection_activity, migrations.RunPython.noop),
    ]
