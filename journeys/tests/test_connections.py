from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from journeys.models import ConnectionRequest, Conversation, Journey, Notification, UserProfile


User = get_user_model()


class ConnectionRequestTests(TestCase):
    def setUp(self):
        self.traveller = User.objects.create_user(username="damon", password="SafePass123!")
        self.requester = User.objects.create_user(username="jgupta", password="SafePass123!")
        UserProfile.objects.create(user=self.traveller)
        UserProfile.objects.create(user=self.requester)
        self.journey = Journey.objects.create(
            traveller=self.traveller,
            departure_city="DUB",
            arrival_city="BLR",
            departure_date=date(2026, 12, 16),
        )

    def test_login_is_required_to_send_a_connection_request(self):
        response = self.client.post(reverse("journeys:send", args=[self.journey.id]))
        self.assertRedirects(response, f"/accounts/login/?next=/connections/send/{self.journey.id}/")
        self.assertFalse(ConnectionRequest.objects.exists())

    def test_sending_request_creates_activity_for_both_people(self):
        self.client.force_login(self.requester)
        response = self.client.post(reverse("journeys:send", args=[self.journey.id]))

        self.assertRedirects(response, reverse("journeys:notifications"))
        self.assertTrue(ConnectionRequest.objects.filter(journey=self.journey, requester=self.requester).exists())
        self.assertTrue(Notification.objects.filter(user=self.requester, text__startswith="You sent a connection request").exists())
        self.assertTrue(Notification.objects.filter(user=self.traveller, text__startswith="jgupta sent you").exists())

    def test_traveller_can_accept_and_create_a_private_conversation(self):
        item = ConnectionRequest.objects.create(journey=self.journey, requester=self.requester)
        self.client.force_login(self.traveller)
        response = self.client.post(reverse("journeys:respond", args=[item.id, "accept"]))

        item.refresh_from_db()
        self.assertEqual(item.status, ConnectionRequest.Status.ACCEPTED)
        self.assertTrue(Conversation.objects.filter(connection_request=item).exists())
        self.assertTrue(Notification.objects.filter(user=self.traveller, text__startswith="You accepted").exists())
        self.assertTrue(Notification.objects.filter(user=self.requester, text__startswith="damon accepted").exists())
        self.assertEqual(response.status_code, 302)

    def test_user_cannot_send_a_request_to_their_own_journey(self):
        self.client.force_login(self.traveller)
        self.client.post(reverse("journeys:send", args=[self.journey.id]))
        self.assertFalse(ConnectionRequest.objects.exists())
