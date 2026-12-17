from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from journeys.models import Journey, UserProfile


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
