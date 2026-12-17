from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from journeys.models import Journey


User = get_user_model()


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
