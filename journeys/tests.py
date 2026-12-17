from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import ConnectionRequest, Conversation, EmailVerificationCode, Journey, Notification, UserProfile


User = get_user_model()


class JourneySearchTests(TestCase):
    def setUp(self):
        self.traveller = User.objects.create_user(username="damon", password="SafePass123!")
        UserProfile.objects.create(user=self.traveller, email_verified=True)
        self.matching_journey = Journey.objects.create(
            traveller=self.traveller,
            departure_city="DUB",
            arrival_city="BLR",
            departure_date=date(2026, 12, 16),
            layover_airport="DOH",
            layover_terminal="T1",
        )
        self.outside_range_journey = Journey.objects.create(
            traveller=self.traveller,
            departure_city="DUB",
            arrival_city="BLR",
            departure_date=date(2026, 12, 25),
            layover_airport="DOH",
            layover_terminal="T1",
        )

    def test_searches_by_layover_and_date_range(self):
        response = self.client.get(reverse("journeys:search"), {
            "layover_airport": "DOH",
            "layover_terminal": "T1",
            "departure_date_from": "2026-12-15",
            "departure_date_to": "2026-12-17",
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["journeys"]), [self.matching_journey])

    def test_requires_a_location_and_both_range_dates(self):
        response = self.client.get(reverse("journeys:search"), {
            "departure_date_from": "2026-12-15",
            "departure_date_to": "2026-12-17",
        })
        self.assertContains(response, "Enter a departure city, arrival city, or layover airport")

        response = self.client.get(reverse("journeys:search"), {
            "departure_city": "DUB",
            "departure_date_from": "2026-12-15",
        })
        self.assertContains(response, "Select both a travel date from and a travel date to")

    def test_rejects_an_invalid_date_range(self):
        response = self.client.get(reverse("journeys:search"), {
            "departure_city": "DUB",
            "departure_date_from": "2026-12-17",
            "departure_date_to": "2026-12-15",
        })
        self.assertContains(response, "Travel date to must be on or after travel date from")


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


class JourneyOwnershipTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="SafePass123!")
        self.other_user = User.objects.create_user(username="other", password="SafePass123!")
        self.journey = Journey.objects.create(
            traveller=self.owner,
            departure_city="DUB",
            arrival_city="BLR",
            departure_date=date(2026, 12, 16),
        )

    def test_edit_page_prefills_the_saved_date(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("journeys:edit_journey", args=[self.journey.id]))
        self.assertContains(response, 'name="departure_date" value="2026-12-16"')

    def test_other_user_cannot_edit_or_delete_a_journey(self):
        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(reverse("journeys:edit_journey", args=[self.journey.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse("journeys:delete_journey", args=[self.journey.id])).status_code, 404)
        self.assertTrue(Journey.objects.filter(pk=self.journey.id).exists())


@override_settings(EMAIL_HOST_USER="smtp-user", EMAIL_HOST_PASSWORD="smtp-key", DEFAULT_FROM_EMAIL="noreply@example.com")
class RegistrationTests(TestCase):
    @patch("journeys.views.secrets.randbelow", return_value=123456)
    @patch("journeys.views.send_mail")
    def test_email_verification_then_registration_creates_a_verified_profile(self, send_mail, _random_number):
        response = self.client.post(reverse("register"), {"email": "person@example.com"})
        self.assertRedirects(response, reverse("journeys:verify_email"))
        verification = EmailVerificationCode.objects.get(email="person@example.com")
        self.assertTrue(check_password("123456", verification.code_hash))
        send_mail.assert_called_once()

        response = self.client.post(reverse("journeys:verify_email"), {"code": "123456"})
        self.assertRedirects(response, reverse("journeys:register_details"))

        response = self.client.post(reverse("journeys:register_details"), {
            "username": "verifiedperson",
            "first_name": "Verified",
            "last_name": "Person",
            "phone_number": "",
            "languages": "Hindi",
            "password1": "SafePass123!",
            "password2": "SafePass123!",
            "terms_accepted": "on",
        })
        self.assertRedirects(response, reverse("journeys:home"))
        user = User.objects.get(username="verifiedperson")
        self.assertTrue(user.profile.email_verified)
        self.assertEqual(user.profile.languages, "Hindi")


class NotificationActivityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="activityuser", password="SafePass123!")
        UserProfile.objects.create(user=self.user)

    def test_activity_log_is_newest_first_and_marks_items_read(self):
        older = Notification.objects.create(user=self.user, text="Older activity")
        newer = Notification.objects.create(user=self.user, text="Newer activity")
        Notification.objects.filter(pk=older.pk).update(created_at=timezone.now() - timedelta(days=1))

        self.client.force_login(self.user)
        response = self.client.get(reverse("journeys:notifications"))

        self.assertEqual(list(response.context["notifications"]), [newer, older])
        self.assertFalse(Notification.objects.filter(user=self.user, is_read=True).count() == 0)
