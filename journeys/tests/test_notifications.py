from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from journeys.models import Notification, UserProfile


User = get_user_model()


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
        self.assertTrue(Notification.objects.filter(user=self.user, is_read=True).exists())
