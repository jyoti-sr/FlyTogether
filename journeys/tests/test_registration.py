from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.test import TestCase, override_settings
from django.urls import reverse

from journeys.models import EmailVerificationCode


User = get_user_model()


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
